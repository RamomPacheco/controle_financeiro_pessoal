from __future__ import annotations

import uuid
from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Optional

from django.db.models import Sum

from .models import Account, Budget, Goal, Transaction, TransactionKind

ALERT_THRESHOLDS = (80, 100)


def month_bounds(year: int, month: int) -> tuple[date, date]:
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


def account_balance(account: Account) -> Decimal:
    inc = account.transactions.filter(kind=TransactionKind.INCOME).aggregate(total=Sum("amount"))["total"] or Decimal(0)
    exp = account.transactions.filter(kind=TransactionKind.EXPENSE).aggregate(total=Sum("amount"))["total"] or Decimal(0)
    return Decimal(account.initial_balance) + Decimal(inc) - Decimal(exp)


def total_balance_all_accounts() -> Decimal:
    total = Decimal("0")
    for acc in Account.objects.all():
        total += account_balance(acc)
    return total


def add_installment_series(
    *,
    account: Account,
    category,
    total_amount: Decimal,
    kind: str,
    first_date: date,
    num_installments: int,
    description: Optional[str],
) -> tuple[uuid.UUID, list[Transaction]]:
    n = max(1, min(int(num_installments), 60))
    group_id = uuid.uuid4()
    amounts = split_total_into_installments(total_amount, n)
    base_desc = (description or "").strip()
    created: list[Transaction] = []
    for i in range(n):
        occurred_on = add_calendar_months(first_date, i)
        suf = f"[Parcela {i + 1}/{n}]"
        desc = f"{base_desc} {suf}".strip() if base_desc else suf
        t = Transaction.objects.create(
            account=account,
            category=category,
            amount=amounts[i],
            kind=kind,
            occurred_on=occurred_on,
            description=desc,
            installment_group_id=group_id,
            installment_n=i + 1,
            installment_of=n,
        )
        created.append(t)
    return group_id, created


def delete_installment_group(group_id) -> int:
    qs = Transaction.objects.filter(installment_group_id=group_id)
    count = qs.count()
    qs.delete()
    return count


@dataclass
class MonthSummary:
    year: int
    month: int
    income: Decimal
    expense: Decimal
    balance_flow: Decimal


def month_summary(year: int, month: int) -> MonthSummary:
    start, end = month_bounds(year, month)
    qs = Transaction.objects.filter(occurred_on__gte=start, occurred_on__lte=end)
    income = qs.filter(kind=TransactionKind.INCOME).aggregate(total=Sum("amount"))["total"] or Decimal(0)
    expense = qs.filter(kind=TransactionKind.EXPENSE).aggregate(total=Sum("amount"))["total"] or Decimal(0)
    inc_d, exp_d = Decimal(income), Decimal(expense)
    return MonthSummary(year=year, month=month, income=inc_d, expense=exp_d, balance_flow=inc_d - exp_d)


def _by_category_month(year: int, month: int, kind: str) -> list[dict[str, Any]]:
    start, end = month_bounds(year, month)
    rows = (
        Transaction.objects.filter(kind=kind, occurred_on__gte=start, occurred_on__lte=end)
        .values("category__name", "category__color")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )
    default_color = "#22c55e" if kind == TransactionKind.INCOME else "#94a3b8"
    return [
        {
            "categoria": r["category__name"] or "(sem categoria)",
            "cor": r["category__color"] or default_color,
            "total": float(r["total"]),
        }
        for r in rows
        if r["category__name"] is not None
    ]


def expense_by_category_month(year: int, month: int) -> list[dict[str, Any]]:
    return _by_category_month(year, month, TransactionKind.EXPENSE)


def income_by_category_month(year: int, month: int) -> list[dict[str, Any]]:
    return _by_category_month(year, month, TransactionKind.INCOME)


def daily_net_series(year: int, month: int) -> list[dict[str, Any]]:
    start, end = month_bounds(year, month)
    qs = Transaction.objects.filter(occurred_on__gte=start, occurred_on__lte=end)
    inc_rows = {
        r["occurred_on"]: float(r["total"])
        for r in qs.filter(kind=TransactionKind.INCOME).values("occurred_on").annotate(total=Sum("amount"))
    }
    exp_rows = {
        r["occurred_on"]: float(r["total"])
        for r in qs.filter(kind=TransactionKind.EXPENSE).values("occurred_on").annotate(total=Sum("amount"))
    }
    data = []
    cum = 0.0
    d = start
    while d <= end:
        net = inc_rows.get(d, 0.0) - exp_rows.get(d, 0.0)
        cum += net
        data.append({"data": d.isoformat(), "liquido_dia": net, "liquido_acumulado": cum})
        d += timedelta(days=1)
    return data


def last_n_months_summaries(n: int = 6) -> list[dict[str, Any]]:
    today = date.today()
    rows = []
    y, m = today.year, today.month
    for _ in range(n):
        s = month_summary(y, m)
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
    return list(reversed(rows))


def recent_transactions(limit: int = 12):
    return list(Transaction.objects.select_related("account", "category").order_by("-occurred_on", "-id")[:limit])


def installment_activity_in_month(year: int, month: int) -> list[dict[str, Any]]:
    start, end = month_bounds(year, month)
    txs_month = (
        Transaction.objects.select_related("account", "category")
        .filter(occurred_on__gte=start, occurred_on__lte=end, installment_group_id__isnull=False)
        .order_by("installment_group_id", "installment_n")
    )
    out: list[dict[str, Any]] = []
    seen: set = set()
    for t in txs_month:
        gid = t.installment_group_id
        if gid in seen:
            continue
        seen.add(gid)
        all_parts = Transaction.objects.filter(installment_group_id=gid).order_by("installment_n")
        total_plan = sum(float(x.amount) for x in all_parts)
        base_txt = (t.description or "").split("[Parcela")[0].strip()
        out.append(
            {
                "grupo_id": str(gid),
                "resumo": base_txt or (t.description or "Parcelamento"),
                "parcela_este_mes": f"{t.installment_n}/{t.installment_of}",
                "valor_este_mes": float(t.amount),
                "total_geral": total_plan,
                "n_parcelas": t.installment_of,
                "conta": t.account.name,
                "categoria": t.category.name if t.category else "",
                "vencimento": t.occurred_on.isoformat(),
            }
        )
    return out


def budgets_vs_actual(year: int, month: int) -> list[dict[str, Any]]:
    start, end = month_bounds(year, month)
    rows = []
    for b in Budget.objects.select_related("category").filter(year=year, month=month):
        spent = (
            Transaction.objects.filter(
                category_id=b.category_id,
                kind=TransactionKind.EXPENSE,
                occurred_on__gte=start,
                occurred_on__lte=end,
            ).aggregate(total=Sum("amount"))["total"]
            or Decimal(0)
        )
        limit = float(b.amount_limit)
        sp = float(spent)
        rows.append(
            {
                "categoria": b.category.name,
                "limite": limit,
                "gasto": sp,
                "restante": limit - sp,
                "pct": (sp / limit * 100) if limit > 0 else 0.0,
            }
        )
    return sorted(rows, key=lambda x: x["pct"], reverse=True)


def top_priority_goal() -> Optional[Goal]:
    return Goal.objects.filter(is_active=True).first()


def _goal_alert_suffix(goal: Optional[Goal]) -> str:
    if goal is None:
        return ""
    restante = Decimal(goal.target_amount) - Decimal(goal.current_amount)
    return f" Nesse ritmo, pode comprometer sua meta '{goal.name}' (faltam R$ {restante:.2f})."


def budget_alerts(year: int, month: int) -> list[dict[str, Any]]:
    goal = top_priority_goal()
    rows = []
    for row in budgets_vs_actual(year, month):
        pct = row["pct"]
        if pct < ALERT_THRESHOLDS[0]:
            continue
        nivel = "estourado" if pct >= 100 else "aviso"
        mensagem = f"Você já usou {pct:.0f}% do orçamento de {row['categoria']}." + _goal_alert_suffix(goal)
        rows.append(
            {
                **row,
                "nivel": nivel,
                "meta_nome": goal.name if goal else None,
                "meta_restante": float(Decimal(goal.target_amount) - Decimal(goal.current_amount)) if goal else None,
                "mensagem": mensagem,
            }
        )
    return rows


def budget_threshold_crossed(
    category_id: Optional[int],
    year: int,
    month: int,
    added_amount: Decimal,
    exclude_transaction_id: Optional[int] = None,
) -> Optional[int]:
    """Retorna o limiar (80/100) cruzado por `added_amount`, ou None se nenhum foi cruzado.

    `exclude_transaction_id` permite checar uma transação que já foi salva no banco
    (ex: parcelamentos, criados em lote por add_installment_series) sem contá-la duas vezes.
    """
    if category_id is None:
        return None
    try:
        budget = Budget.objects.get(category_id=category_id, year=year, month=month)
    except Budget.DoesNotExist:
        return None
    limit = Decimal(budget.amount_limit)
    if limit <= 0:
        return None
    start, end = month_bounds(year, month)
    qs = Transaction.objects.filter(
        category_id=category_id,
        kind=TransactionKind.EXPENSE,
        occurred_on__gte=start,
        occurred_on__lte=end,
    )
    if exclude_transaction_id is not None:
        qs = qs.exclude(pk=exclude_transaction_id)
    spent_before = qs.aggregate(total=Sum("amount"))["total"] or Decimal(0)
    spent_after = Decimal(spent_before) + Decimal(added_amount)
    pct_before = float(spent_before) / float(limit) * 100
    pct_after = float(spent_after) / float(limit) * 100
    crossed = None
    for threshold in ALERT_THRESHOLDS:
        if pct_before < threshold <= pct_after:
            crossed = threshold
    return crossed
