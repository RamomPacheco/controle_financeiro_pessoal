from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from finance_core import services as svc
from finance_core.database import get_session
from finance_core.models import Account, Category, TransactionKind


def make_account(session, name="Conta principal", initial=Decimal("0")) -> Account:
    acc = Account(name=name, account_type="checking", initial_balance=initial)
    session.add(acc)
    session.flush()
    return acc


def make_category(session, name, kind) -> Category:
    cat = Category(name=name, kind=kind)
    session.add(cat)
    session.flush()
    return cat


def test_seed_if_empty_populates_data(session):
    svc.seed_if_empty(session)
    assert len(svc.list_accounts(session)) == 1
    assert len(svc.list_categories(session)) == 8


def test_seed_if_empty_is_noop_when_data_exists(session):
    make_account(session)
    svc.seed_if_empty(session)
    assert len(svc.list_accounts(session)) == 1


def test_account_balance_combines_initial_income_and_expense(session):
    acc = make_account(session, initial=Decimal("100.00"))
    cat_inc = make_category(session, "Salário", TransactionKind.INCOME.value)
    cat_exp = make_category(session, "Mercado", TransactionKind.EXPENSE.value)
    svc.add_transaction(session, acc.id, cat_inc.id, Decimal("50.00"), TransactionKind.INCOME.value, date(2026, 1, 5))
    svc.add_transaction(session, acc.id, cat_exp.id, Decimal("30.00"), TransactionKind.EXPENSE.value, date(2026, 1, 6))
    assert svc.account_balance(session, acc) == Decimal("120.00")


def test_total_balance_all_accounts_sums_every_account(session):
    a1 = make_account(session, "A", Decimal("100"))
    make_account(session, "B", Decimal("200"))
    cat = make_category(session, "Outros", TransactionKind.EXPENSE.value)
    svc.add_transaction(session, a1.id, cat.id, Decimal("40"), TransactionKind.EXPENSE.value, date(2026, 1, 1))
    assert svc.total_balance_all_accounts(session) == Decimal("260")


def test_month_summary_only_counts_transactions_in_range(session):
    acc = make_account(session)
    cat_inc = make_category(session, "Salário", TransactionKind.INCOME.value)
    cat_exp = make_category(session, "Mercado", TransactionKind.EXPENSE.value)
    svc.add_transaction(session, acc.id, cat_inc.id, Decimal("1000"), TransactionKind.INCOME.value, date(2026, 3, 1))
    svc.add_transaction(session, acc.id, cat_exp.id, Decimal("400"), TransactionKind.EXPENSE.value, date(2026, 3, 31))
    svc.add_transaction(session, acc.id, cat_exp.id, Decimal("999"), TransactionKind.EXPENSE.value, date(2026, 4, 1))

    ms = svc.month_summary(session, 2026, 3)
    assert ms.income == Decimal("1000")
    assert ms.expense == Decimal("400")
    assert ms.balance_flow == Decimal("600")


def test_split_total_into_installments_preserves_total_with_rounding():
    parts = svc.split_total_into_installments(Decimal("100.00"), 3)
    assert len(parts) == 3
    assert sum(parts) == Decimal("100.00")
    assert parts[0] == Decimal("33.34")
    assert parts[1] == parts[2] == Decimal("33.33")


def test_split_total_into_installments_clamps_n_between_1_and_60():
    assert len(svc.split_total_into_installments(Decimal("10"), 0)) == 1
    assert len(svc.split_total_into_installments(Decimal("10"), 999)) == 60


def test_add_calendar_months_clamps_day_to_shorter_month():
    assert svc.add_calendar_months(date(2026, 1, 31), 1) == date(2026, 2, 28)
    assert svc.add_calendar_months(date(2026, 1, 31), 0) == date(2026, 1, 31)


def test_add_calendar_months_rolls_over_year():
    assert svc.add_calendar_months(date(2026, 12, 15), 2) == date(2027, 2, 15)


def test_add_installment_series_creates_n_transactions_with_shared_group(session):
    acc = make_account(session)
    cat = make_category(session, "Eletrônicos", TransactionKind.EXPENSE.value)
    group_id, parts = svc.add_installment_series(
        session, acc.id, cat.id, Decimal("100.00"), TransactionKind.EXPENSE.value, date(2026, 1, 31), 3, "Notebook"
    )
    assert len(parts) == 3
    assert all(t.installment_group_id == group_id for t in parts)
    assert [t.occurred_on for t in parts] == [date(2026, 1, 31), date(2026, 2, 28), date(2026, 3, 31)]
    assert [t.installment_n for t in parts] == [1, 2, 3]
    assert sum(t.amount for t in parts) == Decimal("100.00")
    assert parts[0].description == "Notebook [Parcela 1/3]"


def test_delete_transaction_removes_existing_and_reports_missing():
    with get_session() as s1:
        acc = make_account(s1)
        cat = make_category(s1, "Outros", TransactionKind.EXPENSE.value)
        t = svc.add_transaction(s1, acc.id, cat.id, Decimal("10"), TransactionKind.EXPENSE.value, date(2026, 1, 1))
        tid = t.id

    with get_session() as s2:
        assert svc.delete_transaction(s2, tid) is True
    with get_session() as s3:
        assert svc.delete_transaction(s3, tid) is False
        assert svc.delete_transaction(s3, -1) is False


def test_delete_installment_group_removes_all_parts():
    with get_session() as s1:
        acc = make_account(s1)
        cat = make_category(s1, "Eletrônicos", TransactionKind.EXPENSE.value)
        group_id, _parts = svc.add_installment_series(
            s1, acc.id, cat.id, Decimal("60"), TransactionKind.EXPENSE.value, date(2026, 1, 1), 3, None
        )

    with get_session() as s2:
        removed = svc.delete_installment_group(s2, group_id)
        assert removed == 3
    with get_session() as s3:
        assert svc.installment_activity_in_month(s3, 2026, 1) == []


def test_budgets_vs_actual_computes_spent_and_percentage(session):
    acc = make_account(session)
    cat = make_category(session, "Alimentação", TransactionKind.EXPENSE.value)
    svc.upsert_budget(session, cat.id, 2026, 3, Decimal("200"))
    svc.add_transaction(session, acc.id, cat.id, Decimal("50"), TransactionKind.EXPENSE.value, date(2026, 3, 10))

    rows = svc.budgets_vs_actual(session, 2026, 3)
    assert len(rows) == 1
    assert rows[0]["categoria"] == "Alimentação"
    assert rows[0]["limite"] == 200.0
    assert rows[0]["gasto"] == 50.0
    assert rows[0]["restante"] == 150.0
    assert rows[0]["pct"] == pytest.approx(25.0)


def test_upsert_budget_updates_existing_limit(session):
    cat = make_category(session, "Lazer", TransactionKind.EXPENSE.value)
    b1 = svc.upsert_budget(session, cat.id, 2026, 5, Decimal("100"))
    b2 = svc.upsert_budget(session, cat.id, 2026, 5, Decimal("150"))
    assert b1.id == b2.id
    assert b2.amount_limit == Decimal("150")


def test_create_category_if_missing_rejects_duplicate(session):
    msg1 = svc.create_category_if_missing(session, "Viagem", TransactionKind.EXPENSE.value)
    msg2 = svc.create_category_if_missing(session, "Viagem", TransactionKind.EXPENSE.value)
    assert msg1.startswith("OK:")
    assert "já existe" in msg2


def test_create_category_if_missing_rejects_empty_name(session):
    msg = svc.create_category_if_missing(session, "   ", TransactionKind.EXPENSE.value)
    assert msg.startswith("Erro")


def test_create_category_if_missing_is_case_insensitive(session):
    msg1 = svc.create_category_if_missing(session, "Salário", TransactionKind.INCOME.value)
    msg2 = svc.create_category_if_missing(session, "salário", TransactionKind.INCOME.value)
    assert msg1.startswith("OK:")
    assert "já existe" in msg2
    assert len(svc.list_categories(session)) == 1
