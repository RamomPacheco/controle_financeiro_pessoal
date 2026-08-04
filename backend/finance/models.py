from django.db import models
from django.db.models.functions import Lower


class AccountType(models.TextChoices):
    CHECKING = "checking", "Corrente"
    SAVINGS = "savings", "Poupança"
    CREDIT = "credit", "Crédito"
    CASH = "cash", "Dinheiro"
    INVESTMENT = "investment", "Investimento"


class TransactionKind(models.TextChoices):
    INCOME = "income", "Receita"
    EXPENSE = "expense", "Despesa"


class Account(models.Model):
    name = models.CharField(max_length=120)
    account_type = models.CharField(
        max_length=32, choices=AccountType.choices, default=AccountType.CHECKING
    )
    initial_balance = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    institution = models.CharField(max_length=120, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Category(models.Model):
    name = models.CharField(max_length=120)
    kind = models.CharField(max_length=16, choices=TransactionKind.choices, default=TransactionKind.EXPENSE)
    color = models.CharField(max_length=16, blank=True, null=True)

    class Meta:
        ordering = ["kind", "name"]
        constraints = [
            models.UniqueConstraint(Lower("name"), name="category_name_ci_uniq"),
        ]

    def __str__(self) -> str:
        return self.name


class Transaction(models.Model):
    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="transactions")
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, related_name="transactions", null=True, blank=True
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    kind = models.CharField(max_length=16, choices=TransactionKind.choices)
    occurred_on = models.DateField(db_index=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    installment_group_id = models.UUIDField(null=True, blank=True, db_index=True)
    installment_n = models.PositiveSmallIntegerField(null=True, blank=True)
    installment_of = models.PositiveSmallIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["-occurred_on", "-id"]

    def __str__(self) -> str:
        return f"{self.occurred_on} · {self.account_id} · {self.amount}"


class Budget(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="budgets")
    year = models.PositiveSmallIntegerField()
    month = models.PositiveSmallIntegerField()
    amount_limit = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["category", "year", "month"], name="budget_category_year_month_uniq"),
        ]

    def __str__(self) -> str:
        return f"{self.category_id} {self.year}-{self.month:02d}"
