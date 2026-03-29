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
    lines = [f"- {c.name} ({c.kind})" for c in cats]
    return "Categorias:\n" + "\n".join(lines)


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
        lines.append(
            f"{t.occurred_on} | {t.account.name} | {cat} | {sign}R$ {float(t.amount):.2f} | {t.description or ''}"
        )
    return "\n".join(lines)


@tool
def registrar_transacao(
    conta_nome: Annotated[str, "Nome exato ou parcial da conta"],
    categoria_nome: Annotated[Optional[str], "Nome da categoria ou vazio"],
    valor: Annotated[float, "Valor em reais, positivo"],
    tipo: Annotated[str, "'receita' ou 'despesa'"],
    data_iso: Annotated[str, "Data YYYY-MM-DD"],
    descricao: Annotated[Optional[str], "Descrição livre"],
) -> str:
    """Registra uma nova receita ou despesa. Use nomes de conta e categoria que existam no sistema."""
    kind = TransactionKind.INCOME.value if tipo.lower().startswith("rec") else TransactionKind.EXPENSE.value
    d = date.fromisoformat(data_iso.strip()[:10])
    with get_session() as s:
        accounts = list_accounts(s)
        acc = next((a for a in accounts if conta_nome.lower() in a.name.lower()), None)
        if not acc:
            nomes = ", ".join(a.name for a in accounts)
            return f"Conta não encontrada. Contas: {nomes or '(nenhuma)'}"

        cat_id = None
        if categoria_nome:
            cats = svc.list_categories(s)
            cat = next((c for c in cats if c.name.lower() == categoria_nome.lower()), None)
            if not cat:
                cat = next((c for c in cats if categoria_nome.lower() in c.name.lower()), None)
            if not cat:
                return "Categoria não encontrada."
            if cat.kind != kind:
                return f"Categoria '{cat.name}' é do tipo {cat.kind}, mas a transação é {kind}."
            cat_id = cat.id

        svc.add_transaction(
            s,
            account_id=acc.id,
            category_id=cat_id,
            amount=Decimal(str(valor)),
            kind=kind,
            occurred_on=d,
            description=descricao,
        )
    tipo_pt = "Receita" if kind == TransactionKind.INCOME.value else "Despesa"
    return f"OK: {tipo_pt} de R$ {valor:.2f} registrada em {acc.name} ({data_iso})."


def all_tools():
    return [
        saldo_consolidado,
        listar_categorias,
        resumo_financeiro_mes,
        despesas_por_categoria,
        receitas_por_categoria,
        contexto_dashboard,
        ultimas_transacoes,
        registrar_transacao,
    ]
