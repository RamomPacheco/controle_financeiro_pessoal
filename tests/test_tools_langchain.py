from __future__ import annotations

from datetime import date

import pytest

from finance_core import services as svc
from finance_core.database import get_session
from finance_core.models import TransactionKind
from finance_core.tools_langchain import (
    criar_categoria,
    listar_categorias,
    parse_data_lancamento,
    registrar_transacao,
    saldo_consolidado,
)


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("2026-03-15", date(2026, 3, 15)),
        ("2026-03", date(2026, 3, 1)),
        ("15/03/2026", date(2026, 3, 15)),
        ("20260315", date(2026, 3, 15)),
        ("2026-03-15T10:00:00", date(2026, 3, 15)),
    ],
)
def test_parse_data_lancamento_accepted_formats(raw, expected):
    assert parse_data_lancamento(raw) == expected


def test_parse_data_lancamento_rejects_empty_and_garbage():
    with pytest.raises(ValueError):
        parse_data_lancamento("")
    with pytest.raises(ValueError):
        parse_data_lancamento("not-a-date")


def test_saldo_consolidado_reflects_seeded_account():
    with get_session() as s:
        svc.seed_if_empty(s)
    result = saldo_consolidado.invoke({})
    assert "Saldo consolidado" in result


def test_criar_categoria_then_duplicate():
    r1 = criar_categoria.invoke({"nome": "Pets", "tipo": "despesa"})
    r2 = criar_categoria.invoke({"nome": "Pets", "tipo": "despesa"})
    assert r1.startswith("OK:")
    assert "já existe" in r2


def test_listar_categorias_filters_by_type():
    criar_categoria.invoke({"nome": "Bônus", "tipo": "receita"})
    criar_categoria.invoke({"nome": "Farmácia", "tipo": "despesa"})
    only_income = listar_categorias.invoke({"filtro_tipo": "receita"})
    assert "Bônus" in only_income
    assert "Farmácia" not in only_income


def test_registrar_transacao_single_creates_transaction():
    from finance_core.models import Account

    with get_session() as s:
        s.add(Account(name="Conta Teste", account_type="checking", initial_balance=0))
    criar_categoria.invoke({"nome": "Transporte", "tipo": "despesa"})

    result = registrar_transacao.invoke(
        {
            "conta_nome": "Conta Teste",
            "valor": 89.9,
            "tipo": "despesa",
            "data_iso": "2026-03-10",
            "categoria_nome": "Transporte",
            "descricao": "Uber",
            "num_parcelas": 1,
        }
    )
    assert result.startswith("OK:")
    assert "89.90" in result

    with get_session() as s:
        txs = svc.transactions_in_range(s, date(2026, 3, 1), date(2026, 3, 31))
        assert len(txs) == 1
        assert txs[0].description == "Uber"


def test_registrar_transacao_installments_splits_total():
    with get_session() as s:
        from finance_core.models import Account

        s.add(Account(name="Conta Parcelas", account_type="checking", initial_balance=0))
    criar_categoria.invoke({"nome": "Eletrônicos", "tipo": "despesa"})

    result = registrar_transacao.invoke(
        {
            "conta_nome": "Conta Parcelas",
            "valor": 300.0,
            "tipo": "despesa",
            "data_iso": "2026-01-31",
            "categoria_nome": "Eletrônicos",
            "descricao": "Notebook",
            "num_parcelas": 3,
        }
    )
    assert "parcelada em 3x" in result

    with get_session() as s:
        parc = svc.installment_activity_in_month(s, 2026, 1)
        assert len(parc) == 1
        assert parc[0]["n_parcelas"] == 3
        assert parc[0]["total_geral"] == pytest.approx(300.0)


def test_registrar_transacao_unknown_account_returns_error_message():
    result = registrar_transacao.invoke(
        {
            "conta_nome": "Conta Fantasma",
            "valor": 10.0,
            "tipo": "despesa",
            "data_iso": "2026-01-01",
        }
    )
    assert "não encontrada" in result.lower()


def test_registrar_transacao_category_kind_mismatch():
    with get_session() as s:
        from finance_core.models import Account

        s.add(Account(name="Conta X", account_type="checking", initial_balance=0))
    criar_categoria.invoke({"nome": "Salário", "tipo": "receita"})

    result = registrar_transacao.invoke(
        {
            "conta_nome": "Conta X",
            "valor": 10.0,
            "tipo": "despesa",
            "data_iso": "2026-01-01",
            "categoria_nome": "Salário",
        }
    )
    assert "tipo" in result.lower()
