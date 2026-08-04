from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand

from finance.models import Account, Budget, Category, Transaction, TransactionKind


class Command(BaseCommand):
    help = "Popula o banco com uma conta, categorias, transações e orçamentos de exemplo (idempotente: não roda se já houver contas)."

    def handle(self, *args, **options):
        if Account.objects.exists():
            self.stdout.write(self.style.WARNING("Já existem contas cadastradas — nada foi feito."))
            return

        account = Account.objects.create(
            name="Conta principal",
            account_type="checking",
            initial_balance=Decimal("2500.00"),
            institution="Banco",
        )

        categories = {
            "Salário": Category.objects.create(name="Salário", kind=TransactionKind.INCOME, color="#22c55e"),
            "Freelance": Category.objects.create(name="Freelance", kind=TransactionKind.INCOME, color="#16a34a"),
            "Moradia": Category.objects.create(name="Moradia", kind=TransactionKind.EXPENSE, color="#ef4444"),
            "Alimentação": Category.objects.create(name="Alimentação", kind=TransactionKind.EXPENSE, color="#f97316"),
            "Transporte": Category.objects.create(name="Transporte", kind=TransactionKind.EXPENSE, color="#eab308"),
            "Saúde": Category.objects.create(name="Saúde", kind=TransactionKind.EXPENSE, color="#a855f7"),
            "Lazer": Category.objects.create(name="Lazer", kind=TransactionKind.EXPENSE, color="#ec4899"),
            "Outros": Category.objects.create(name="Outros", kind=TransactionKind.EXPENSE, color="#64748b"),
        }

        today = date.today()
        first_of_month = date(today.year, today.month, 1)

        demo_transactions = [
            (categories["Salário"], TransactionKind.INCOME, Decimal("6200.00"), "Salário mensal"),
            (categories["Moradia"], TransactionKind.EXPENSE, Decimal("1800.00"), "Aluguel"),
            (categories["Alimentação"], TransactionKind.EXPENSE, Decimal("950.50"), "Supermercado"),
            (categories["Transporte"], TransactionKind.EXPENSE, Decimal("320.00"), "Combustível"),
            (categories["Lazer"], TransactionKind.EXPENSE, Decimal("180.00"), "Streaming"),
        ]
        for category, kind, amount, description in demo_transactions:
            Transaction.objects.create(
                account=account,
                category=category,
                amount=amount,
                kind=kind,
                occurred_on=first_of_month,
                description=description,
            )

        for category_name, limit in [("Moradia", Decimal("2000")), ("Alimentação", Decimal("1200"))]:
            Budget.objects.create(
                category=categories[category_name],
                year=today.year,
                month=today.month,
                amount_limit=limit,
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Criados: 1 conta, {len(categories)} categorias, {len(demo_transactions)} transações, 2 orçamentos."
            )
        )
