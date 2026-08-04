from __future__ import annotations

from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
import uuid
from typing import Any, Optional, Sequence

import pandas as pd
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, selectinload

from finance_core.models import Account, Budget, Category, Transaction, TransactionKind


def seed_if_empty(session: Session) -> None:
    n = session.scalar(select(func.count()).select_from(Account)) or 0
    if n > 0:
        return

    acc = Account(
        name="Conta principal",
        account_type="checking",
        initial_balance=Decimal("2500.00"),
        institution="Banco",
    )
    session.add(acc)
    session.flush()

    categories = [
        ("Salário", TransactionKind.INCOME.value, "#22c55e"),
        ("Freelance", TransactionKind.INCOME.value, "#16a34a"),
        ("Moradia", TransactionKind.EXPENSE.value, "#ef4444"),
        ("Alimentação", TransactionKind.EXPENSE.value, "#f97316"),
        ("Transporte", TransactionKind.EXPENSE.value, "#eab308"),
        ("Saúde", TransactionKind.EXPENSE.value, "#a855f7"),
        ("Lazer", TransactionKind.EXPENSE.value, "#ec4899"),
        ("Outros", TransactionKind.EXPENSE.value, "#64748b"),
    ]
    cat_objs = []
    for name, kind, color in categories:
        c = Category(name=name, kind=kind, color=color)
        session.add(c)
        cat_objs.append(c)
    session.flush()

    by_name = {c.name: c for c in cat_objs}
    today = date.today()
    first_month = date(today.year, today.month, 1)
    txs = [
        (by_name["Salário"], TransactionKind.INCOME.value, Decimal("6200.00"), "Salário mensal", first_month),
        (by_name["Moradia"], TransactionKind.EXPENSE.value, Decimal("1800.00"), "Aluguel", first_month),
        (by_name["Alimentação"], TransactionKind.EXPENSE.value, Decimal("950.50"), "Supermercado", first_month),
        (by_name["Transporte"], TransactionKind.EXPENSE.value, Decimal("320.00"), "Combustível", first_month),
        (by_name["Lazer"], TransactionKind.EXPENSE.value, Decimal("180.00"), "Streaming", first_month),
    ]
    for cat, kind, amt, desc, d in txs:
        session.add(
            Transaction(
                account_id=acc.id,
                category_id=cat.id,
                amount=amt,
                kind=kind,
                occurred_on=d,
                description=desc,
            )
        )

    for cat_name, limit in [("Moradia", Decimal("2000")), ("Alimentação", Decimal("1200"))]:
        c = by_name[cat_name]
        session.add(
            Budget(
                category_id=c.id,
                year=today.year,
                month=today.month,
                amount_limit=limit,
            )
        )


def list_accounts(session: Session) -> Sequence[Account]:
    return session.scalars(select(Account).order_by(Account.name)).all()


def list_categories(session: Session, kind: Optional[str] = None) -> Sequence[Category]:
    q = select(Category).order_by(Category.kind, Category.name)
    if kind:
        q = q.where(Category.kind == kind)
    return session.scalars(q).all()


def create_category_if_missing(
    session: Session, name: str, kind: str, color: Optional[str] = None
) -> str:
    nm = (name or "").strip()
    if not nm:
        return "Erro: nome da categoria vazio."
    existing = session.scalar(select(Category).where(func.lower(Category.name) == nm.lower()))
    if existing:
        tipo = "receita" if existing.kind == TransactionKind.INCOME.value else "despesa"
        return (
            f"A categoria '{nm}' já existe (tipo: {tipo}). "
            f"Use registrar_transacao com categoria_nome='{nm}'."
        )
    c = Category(name=nm, kind=kind, color=color or "#64748b")
    session.add(c)
    session.flush()
    tipo = "receita" if kind == TransactionKind.INCOME.value else "despesa"
    return f"OK: categoria '{nm}' criada ({tipo}). Agora pode registrar transações nela."


def account_balance(session: Session, account: Account) -> Decimal:
    inc = session.scalar(
        select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.account_id == account.id,
            Transaction.kind == TransactionKind.INCOME.value,
        )
    )
    exp = session.scalar(
        select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.account_id == account.id,
            Transaction.kind == TransactionKind.EXPENSE.value,
        )
    )
    return Decimal(str(account.initial_balance)) + Decimal(str(inc or 0)) - Decimal(str(exp or 0))


def total_balance_all_accounts(session: Session) -> Decimal:
    total = Decimal("0")
    for a in list_accounts(session):
        total += account_balance(session, a)
    return total


def _month_bounds(year: int, month: int) -> tuple[date, date]:
    start = date(year, month, 1)
    end = date(year, month, monthrange(year, month)[1])
    return start, end


def add_calendar_months(d: date, months_ahead: int) -> date:
    if months_ahead <= 0:
        return d
    m0 = d.month - 1 + months_ahead
    y = d.year + m0 // 12
    mo = m0 % 12 + 1
    last = monthrange(y, mo)[1]
    return date(y, mo, min(d.day, last))


def split_total_into_installments(total: Decimal, n: int) -> list[Decimal]:
    n = max(1, min(n, 60))
    cents = int((total * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    q, r = divmod(cents, n)
    return [Decimal(q + (1 if i < r else 0)) / Decimal(100) for i in range(n)]


@dataclass
class MonthSummary:
    year: int
    month: int
    income: Decimal
    expense: Decimal
    balance_flow: Decimal


def month_summary(session: Session, year: int, month: int) -> MonthSummary:
    start, end = _month_bounds(year, month)
    income = session.scalar(
        select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.kind == TransactionKind.INCOME.value,
            Transaction.occurred_on >= start,
            Transaction.occurred_on <= end,
        )
    )
    expense = session.scalar(
        select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.kind == TransactionKind.EXPENSE.value,
            Transaction.occurred_on >= start,
            Transaction.occurred_on <= end,
        )
    )
    inc_d = Decimal(str(income or 0))
    exp_d = Decimal(str(expense or 0))
    return MonthSummary(year=year, month=month, income=inc_d, expense=exp_d, balance_flow=inc_d - exp_d)


def count_transactions_in_month(session: Session, year: int, month: int) -> int:
    start, end = _month_bounds(year, month)
    return int(
        session.scalar(
            select(func.count())
            .select_from(Transaction)
            .where(
                Transaction.occurred_on >= start,
                Transaction.occurred_on <= end,
            )
        )
        or 0
    )


def expense_by_category_month(session: Session, year: int, month: int) -> list[dict[str, Any]]:
    start, end = _month_bounds(year, month)
    rows = session.execute(
        select(Category.name, Category.color, func.sum(Transaction.amount))
        .join(Transaction.category)
        .where(
            Transaction.kind == TransactionKind.EXPENSE.value,
            Transaction.occurred_on >= start,
            Transaction.occurred_on <= end,
        )
        .group_by(Category.id)
        .order_by(func.sum(Transaction.amount).desc())
    ).all()
    return [{"categoria": r[0], "cor": r[1] or "#94a3b8", "total": float(r[2])} for r in rows]


def income_by_category_month(session: Session, year: int, month: int) -> list[dict[str, Any]]:
    start, end = _month_bounds(year, month)
    rows = session.execute(
        select(Category.name, Category.color, func.sum(Transaction.amount))
        .join(Transaction.category)
        .where(
            Transaction.kind == TransactionKind.INCOME.value,
            Transaction.occurred_on >= start,
            Transaction.occurred_on <= end,
        )
        .group_by(Category.id)
        .order_by(func.sum(Transaction.amount).desc())
    ).all()
    return [{"categoria": r[0], "cor": r[1] or "#22c55e", "total": float(r[2])} for r in rows]


def daily_net_series(session: Session, year: int, month: int) -> pd.DataFrame:
    start, end = _month_bounds(year, month)
    q_inc = (
        select(Transaction.occurred_on.label("d"), func.sum(Transaction.amount).label("inc"))
        .where(
            Transaction.kind == TransactionKind.INCOME.value,
            Transaction.occurred_on >= start,
            Transaction.occurred_on <= end,
        )
        .group_by(Transaction.occurred_on)
    )
    q_exp = (
        select(Transaction.occurred_on.label("d"), func.sum(Transaction.amount).label("exp"))
        .where(
            Transaction.kind == TransactionKind.EXPENSE.value,
            Transaction.occurred_on >= start,
            Transaction.occurred_on <= end,
        )
        .group_by(Transaction.occurred_on)
    )
    inc_rows = {r[0]: float(r[1]) for r in session.execute(q_inc).all()}
    exp_rows = {r[0]: float(r[1]) for r in session.execute(q_exp).all()}
    days = pd.date_range(start.isoformat(), end.isoformat(), freq="D")
    data = []
    cum = 0.0
    for d in days:
        dd = d.date()
        net = inc_rows.get(dd, 0.0) - exp_rows.get(dd, 0.0)
        cum += net
        data.append({"data": dd, "liquido_dia": net, "liquido_acumulado": cum})
    return pd.DataFrame(data)


def last_n_months_summaries(session: Session, n: int = 6) -> pd.DataFrame:
    today = date.today()
    rows = []
    y, m = today.year, today.month
    for _ in range(n):
        s = month_summary(session, y, m)
        rows.append(
            {
                "periodo": f"{y:04d}-{m:02d}",
                "receitas": float(s.income),
                "despesas": float(s.expense),
                "resultado": float(s.balance_flow),
            }
        )
        m -= 1
        if m < 1:
            m = 12
            y -= 1
    return pd.DataFrame(list(reversed(rows)))


def recent_transactions(session: Session, limit: int = 25) -> Sequence[Transaction]:
    stmt: Select[tuple[Transaction]] = (
        select(Transaction)
        .options(selectinload(Transaction.account), selectinload(Transaction.category))
        .order_by(Transaction.occurred_on.desc(), Transaction.id.desc())
        .limit(limit)
    )
    return session.scalars(stmt).all()


def transactions_in_range(
    session: Session, start: date, end: date, account_id: Optional[int] = None
) -> Sequence[Transaction]:
    stmt = (
        select(Transaction)
        .options(selectinload(Transaction.account), selectinload(Transaction.category))
        .where(Transaction.occurred_on >= start, Transaction.occurred_on <= end)
        .order_by(Transaction.occurred_on.desc(), Transaction.id.desc())
    )
    if account_id:
        stmt = stmt.where(Transaction.account_id == account_id)
    return session.scalars(stmt).all()


def add_transaction(
    session: Session,
    account_id: int,
    category_id: Optional[int],
    amount: Decimal,
    kind: str,
    occurred_on: date,
    description: Optional[str] = None,
    *,
    installment_group_id: Optional[str] = None,
    installment_n: Optional[int] = None,
    installment_of: Optional[int] = None,
) -> Transaction:
    t = Transaction(
        account_id=account_id,
        category_id=category_id,
        amount=amount,
        kind=kind,
        occurred_on=occurred_on,
        description=description,
        installment_group_id=installment_group_id,
        installment_n=installment_n,
        installment_of=installment_of,
    )
    session.add(t)
    session.flush()
    return t


def add_installment_series(
    session: Session,
    account_id: int,
    category_id: Optional[int],
    total_amount: Decimal,
    kind: str,
    first_date: date,
    num_installments: int,
    description: Optional[str],
) -> tuple[str, list[Transaction]]:
    n = max(1, min(int(num_installments), 60))
    group_id = str(uuid.uuid4())
    amounts = split_total_into_installments(total_amount, n)
    base_desc = (description or "").strip()
    created: list[Transaction] = []
    for i in range(n):
        od = add_calendar_months(first_date, i)
        suf = f"[Parcela {i + 1}/{n}]"
        desc = f"{base_desc} {suf}".strip() if base_desc else suf
        t = Transaction(
            account_id=account_id,
            category_id=category_id,
            amount=amounts[i],
            kind=kind,
            occurred_on=od,
            description=desc,
            installment_group_id=group_id,
            installment_n=i + 1,
            installment_of=n,
        )
        session.add(t)
        created.append(t)
    session.flush()
    return group_id, created


def delete_transaction(session: Session, tx_id: int) -> bool:
    t = session.get(Transaction, tx_id)
    if not t:
        return False
    session.delete(t)
    return True


def delete_installment_group(session: Session, group_id: str) -> int:
    txs = session.scalars(select(Transaction).where(Transaction.installment_group_id == group_id)).all()
    for t in txs:
        session.delete(t)
    return len(txs)


def installment_activity_in_month(session: Session, year: int, month: int) -> list[dict[str, Any]]:
    start, end = _month_bounds(year, month)
    txs_month = session.scalars(
        select(Transaction)
        .options(selectinload(Transaction.account), selectinload(Transaction.category))
        .where(
            Transaction.occurred_on >= start,
            Transaction.occurred_on <= end,
            Transaction.installment_group_id.isnot(None),
        )
        .order_by(Transaction.installment_group_id, Transaction.installment_n)
    ).all()
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for t in txs_month:
        gid = t.installment_group_id
        if not gid or gid in seen:
            continue
        seen.add(gid)
        all_parts = session.scalars(
            select(Transaction)
            .where(Transaction.installment_group_id == gid)
            .order_by(Transaction.installment_n)
        ).all()
        total_plan = sum(float(x.amount) for x in all_parts)
        base_txt = (t.description or "").split("[Parcela")[0].strip()
        out.append(
            {
                "grupo_id": gid,
                "resumo": base_txt or (t.description or "Parcelamento"),
                "parcela_este_mes": f"{t.installment_n}/{t.installment_of}",
                "valor_este_mes": float(t.amount),
                "total_geral": total_plan,
                "n_parcelas": t.installment_of,
                "conta": t.account.name,
                "categoria": t.category.name if t.category else "",
                "vencimento": t.occurred_on,
            }
        )
    return out


def upsert_budget(session: Session, category_id: int, year: int, month: int, amount_limit: Decimal) -> Budget:
    existing = session.scalar(
        select(Budget).where(
            Budget.category_id == category_id,
            Budget.year == year,
            Budget.month == month,
        )
    )
    if existing:
        existing.amount_limit = amount_limit
        session.flush()
        return existing
    b = Budget(category_id=category_id, year=year, month=month, amount_limit=amount_limit)
    session.add(b)
    session.flush()
    return b


def budgets_vs_actual(session: Session, year: int, month: int) -> list[dict[str, Any]]:
    start, end = _month_bounds(year, month)
    rows = session.execute(
        select(Budget, Category.name, func.coalesce(func.sum(Transaction.amount), 0))
        .join(Budget.category)
        .outerjoin(
            Transaction,
            (Transaction.category_id == Category.id)
            & (Transaction.kind == TransactionKind.EXPENSE.value)
            & (Transaction.occurred_on >= start)
            & (Transaction.occurred_on <= end),
        )
        .where(Budget.year == year, Budget.month == month)
        .group_by(Budget.id, Category.name)
    ).all()
    out = []
    for b, cat_name, spent in rows:
        limit = float(b.amount_limit)
        sp = float(spent or 0)
        out.append(
            {
                "categoria": cat_name,
                "limite": limit,
                "gasto": sp,
                "restante": limit - sp,
                "pct": (sp / limit * 100) if limit > 0 else 0.0,
            }
        )
    return sorted(out, key=lambda x: x["pct"], reverse=True)


def dashboard_context_text(session: Session, year: int, month: int) -> str:
    s = month_summary(session, year, month)
    total = total_balance_all_accounts(session)
    parc = installment_activity_in_month(session, year, month)
    lines = [
        f"Resumo {year}-{month:02d}: receitas R$ {s.income:.2f}, despesas R$ {s.expense:.2f}, resultado R$ {s.balance_flow:.2f}.",
        f"Saldo consolidado (todas as contas, saldo inicial + transações): R$ {total:.2f}.",
    ]
    if parc:
        lines.append(f"Neste mês com vencimento há {len(parc)} parcelamento(s) (compras divididas).")
        for p in parc[:12]:
            lines.append(
                f"Parcelamento: {p['resumo'][:60]} — {p['parcela_este_mes']} "
                f"R$ {p['valor_este_mes']:.2f} (total compra R$ {p['total_geral']:.2f})."
            )
    for row in expense_by_category_month(session, year, month):
        lines.append(f"Despesa {row['categoria']}: R$ {row['total']:.2f}")
    for row in budgets_vs_actual(session, year, month):
        lines.append(
            f"Orçamento {row['categoria']}: limite R$ {row['limite']:.2f}, gasto R$ {row['gasto']:.2f}."
        )
    return "\n".join(lines)
