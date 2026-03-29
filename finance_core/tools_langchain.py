from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Annotated, Optional

from langchain_core.tools import tool

from finance_core.database import get_session
from finance_core.models import TransactionKind
from finance_core.services import (
    dashboard_context_text,
    expense_by_category_month,
    income_by_category_month,
    list_accounts,
    month_summary,
    recent_transactions,
    total_balance_all_accounts,
)
from finance_core import services as svc


def _parse_yyyy_mm(s: str) -> tuple[int, int]:
    parts = s.strip().split("-")
    if len(parts) != 2:
        raise ValueError("Use o formato YYYY-MM, exemplo 2026-03")
    return int(parts[0]), int(parts[1])


def parse_data_lancamento(s: str) -> date:
    """Aceita YYYY-MM-DD, YYYY-MM (assume dia 1) ou DD/MM/AAAA."""
    t = (s or "").strip()
    if not t:
        raise ValueError("Data vazia.")
    if "T" in t:
        t = t.split("T", 1)[0].strip()
    if "/" in t and not t[:4].isdigit():
        segs = [x.strip() for x in t.split("/") if x.strip()]
        if len(segs) == 3:
            d, m, y = int(segs[0]), int(segs[1]), int(segs[2])
            return date(y, m, d)
    parts = [p for p in t.split("-") if p]
    if len(parts) == 3:
        return date(int(parts[0]), int(parts[1]), int(parts[2]))
    if len(parts) == 2:
        return date(int(parts[0]), int(parts[1]), 1)
    if len(parts) == 1 and len(t) == 8 and t.isdigit():
        return date(int(t[:4]), int(t[4:6]), int(t[6:8]))
    raise ValueError(f"Data não reconhecida: {s!r}")


@tool
def saldo_consolidado() -> str:
    """Retorna o saldo total de todas as contas (saldo inicial mais receitas menos despesas)."""
    with get_session() as s:
        total = total_balance_all_accounts(s)
        return f"Saldo consolidado: R$ {total:.2f}"


@tool
def resumo_financeiro_mes(periodo: Annotated[str, "Mês no formato YYYY-MM, ex: 2026-03"]) -> str:
    """Resumo de receitas, despesas e resultado de um mês específico."""
    y, m = _parse_yyyy_mm(periodo)
    with get_session() as s:
        ms = month_summary(s, y, m)
        return (
            f"{periodo}: receitas R$ {ms.income:.2f}, despesas R$ {ms.expense:.2f}, "
            f"resultado (receitas - despesas) R$ {ms.balance_flow:.2f}"
        )


@tool
def despesas_por_categoria(periodo: Annotated[str, "YYYY-MM"]) -> str:
    """Lista despesas agregadas por categoria no mês informado."""
    y, m = _parse_yyyy_mm(periodo)
    with get_session() as s:
        rows = expense_by_category_month(s, y, m)
    if not rows:
        return "Nenhuma despesa no período."
    lines = [f"- {r['categoria']}: R$ {r['total']:.2f}" for r in rows]
    return "Despesas por categoria:\n" + "\n".join(lines)


@tool
def receitas_por_categoria(periodo: Annotated[str, "YYYY-MM"]) -> str:
    """Lista receitas agregadas por categoria no mês informado."""
    y, m = _parse_yyyy_mm(periodo)
    with get_session() as s:
        rows = income_by_category_month(s, y, m)
    if not rows:
        return "Nenhuma receita no período."
    lines = [f"- {r['categoria']}: R$ {r['total']:.2f}" for r in rows]
    return "Receitas por categoria:\n" + "\n".join(lines)


@tool
def contexto_dashboard(periodo: Annotated[str, "YYYY-MM"]) -> str:
    """Bloco de texto com resumo do mês, saldo consolidado, despesas por categoria e orçamentos."""
    y, m = _parse_yyyy_mm(periodo)
    with get_session() as s:
        return dashboard_context_text(s, y, m)


@tool
def listar_categorias(
    filtro_tipo: Annotated[
        Optional[str],
        "Opcional: receita, despesa ou vazio para todas",
    ] = None,
) -> str:
    """Lista categorias cadastradas (nome e tipo). Use antes de registrar para evitar nomes inexistentes."""
    with get_session() as s:
        raw = (filtro_tipo or "").strip().lower()
        if raw.startswith("rec"):
            kind = TransactionKind.INCOME.value
            cats = svc.list_categories(s, kind=kind)
        elif raw.startswith("dep") or raw.startswith("des"):
            kind = TransactionKind.EXPENSE.value
            cats = svc.list_categories(s, kind=kind)
        else:
            cats = svc.list_categories(s)
    if not cats:
        return "Nenhuma categoria cadastrada."
    lines = []
    for c in cats:
        tipo = "receita" if c.kind == TransactionKind.INCOME.value else "despesa"
        lines.append(f"- **{c.name}** (tipo interno: {tipo}) — use o nome **{c.name}** em lançamentos, não a palavra receita/despesa sozinha.")
    return "Categorias (nome exato ou próximo em registrar_transacao):\n" + "\n".join(lines)


@tool
def ultimas_transacoes(limite: Annotated[int, "Quantidade, até 50"] = 15) -> str:
    """Lista as transações mais recentes com conta, categoria, valor e data."""
    limite = max(1, min(limite, 50))
    with get_session() as s:
        txs = recent_transactions(s, limite)
    if not txs:
        return "Nenhuma transação cadastrada."
    lines = []
    for t in txs:
        cat = t.category.name if t.category else "(sem categoria)"
        sign = "+" if t.kind == TransactionKind.INCOME.value else "-"
        par = ""
        if t.installment_n and t.installment_of:
            par = f" [{t.installment_n}/{t.installment_of}]"
        lines.append(
            f"{t.occurred_on} | {t.account.name} | {cat} | {sign}R$ {float(t.amount):.2f}{par} | {t.description or ''}"
        )
    return "\n".join(lines)


@tool
def criar_categoria(
    nome: Annotated[str, "Nome da categoria (ex.: Transporte, Veículos)"],
    tipo: Annotated[str, "receita ou despesa"],
    cor: Annotated[Optional[str], "Cor opcional em hex, ex. #22c55e"] = None,
) -> str:
    """Cria categoria se ainda não existir. Use quando o usuário pedir categoria nova antes de registrar."""
    kind = TransactionKind.INCOME.value if (tipo or "").strip().lower().startswith("rec") else TransactionKind.EXPENSE.value
    with get_session() as s:
        return svc.create_category_if_missing(s, nome, kind, cor)


@tool
def registrar_transacao(
    conta_nome: Annotated[str, "Nome exato ou parcial da conta"],
    valor: Annotated[
        float,
        "À vista: valor do lançamento. Em parcelas (num_parcelas>1): valor TOTAL da compra (será dividido igualmente).",
    ],
    tipo: Annotated[str, "'receita' ou 'despesa'"],
    data_iso: Annotated[str, "Data: YYYY-MM-DD ou YYYY-MM (usa dia 1) — 1ª parcela ou lançamento único"],
    categoria_nome: Annotated[Optional[str], "Nome da categoria cadastrada; omita ou vazio se não usar categoria"] = None,
    descricao: Annotated[Optional[str], "Descrição opcional (ex.: Compra carro)"] = None,
    num_parcelas: Annotated[int, "Parcelas mensais; 1 = à vista"] = 1,
) -> str:
    """Registra receita/despesa à vista ou em parcelas mensais (consecutivas). valor=total se parcelar."""
    kind = TransactionKind.INCOME.value if tipo.lower().startswith("rec") else TransactionKind.EXPENSE.value
    try:
        d = parse_data_lancamento(data_iso)
    except ValueError as e:
        return f"Data inválida ({data_iso!r}): {e}. Use YYYY-MM-DD ou YYYY-MM."
    try:
        npar = int(num_parcelas)
    except (TypeError, ValueError):
        npar = 1
    npar = max(1, min(npar, 60))
    with get_session() as s:
        accounts = list_accounts(s)
        acc = next((a for a in accounts if conta_nome.lower() in a.name.lower()), None)
        if not acc:
            nomes = ", ".join(a.name for a in accounts)
            return f"Conta não encontrada. Contas: {nomes or '(nenhuma)'}"

        cat_id = None
        cat_raw = (categoria_nome or "").strip()
        if cat_raw:
            cats = svc.list_categories(s)
            cat = next((c for c in cats if c.name.lower() == cat_raw.lower()), None)
            if not cat:
                cat = next((c for c in cats if cat_raw.lower() in c.name.lower()), None)
            if not cat:
                return "Categoria não encontrada."
            if cat.kind != kind:
                return f"Categoria '{cat.name}' é do tipo {cat.kind}, mas a transação é {kind}."
            cat_id = cat.id

        total = Decimal(str(valor))
        acc_name = acc.name
        if npar <= 1:
            svc.add_transaction(
                s,
                account_id=acc.id,
                category_id=cat_id,
                amount=total,
                kind=kind,
                occurred_on=d,
                description=descricao,
            )
            s.flush()
            tipo_pt = "Receita" if kind == TransactionKind.INCOME.value else "Despesa"
            return f"OK: {tipo_pt} de R$ {float(total):.2f} registrada em {acc_name} ({data_iso})."

        group_id, parts = svc.add_installment_series(
            s,
            acc.id,
            cat_id,
            total,
            kind,
            d,
            npar,
            descricao,
        )
        s.flush()
        amts = [float(x.amount) for x in parts]
        tipo_pt = "Receita" if kind == TransactionKind.INCOME.value else "Despesa"
        a_min, a_max = min(amts), max(amts)
        short_id = group_id[:8]
        return (
            f"OK: {tipo_pt} parcelada em {npar}x — total R$ {float(total):.2f} em {acc_name}. "
            f"Grupo {short_id}… Parcelas ~R$ {a_min:.2f}–{a_max:.2f}/mês; 1ª em {data_iso}. "
            f"Consulte a aba Dashboard ou Transações por mês de cada vencimento."
        )


def all_tools():
    return [
        saldo_consolidado,
        listar_categorias,
        criar_categoria,
        resumo_financeiro_mes,
        despesas_por_categoria,
        receitas_por_categoria,
        contexto_dashboard,
        ultimas_transacoes,
        registrar_transacao,
    ]
