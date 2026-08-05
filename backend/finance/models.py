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


class Goal(models.Model):
    name = models.CharField(max_length=120)
    target_amount = models.DecimalField(max_digits=14, decimal_places=2)
    current_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    target_date = models.DateField(null=True, blank=True)
    monthly_contribution = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["target_date", "name"]

    def __str__(self) -> str:
        return self.name


class JustificationCategory(models.TextChoices):
    NECESSIDADE_ESTRITA = "necessidade_estrita", "Necessidade Estrita"
    DESEJO = "desejo", "Desejo"
    IMPULSO = "impulso", "Impulso"
    INVESTIMENTO = "investimento", "Investimento"


class PurchaseVerdict(models.TextChoices):
    ALINHADA = "alinhada", "Compra Alinhada"
    ATENCAO = "atencao", "Requer Atenção"
    RISCO = "risco", "Risco aos Objetivos"


class ProfileType(models.TextChoices):
    PLANEJADOR = "planejador", "Planejador"
    IMPULSIVO = "impulsivo", "Impulsivo"
    POUPADOR_EXTREMO = "poupador_extremo", "Poupador Extremo"
    FOCO_CURTO_PRAZO = "foco_curto_prazo", "Focado no Curto Prazo"


class PurchaseRequest(models.Model):
    description = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, related_name="purchase_requests", null=True, blank=True
    )
    justification = models.TextField(blank=True)
    justification_category = models.CharField(max_length=32, choices=JustificationCategory.choices)
    goal = models.ForeignKey(
        Goal, on_delete=models.SET_NULL, related_name="purchase_requests", null=True, blank=True
    )
    verdict = models.CharField(max_length=16, choices=PurchaseVerdict.choices)
    impact_text = models.TextField()
    profile_reading = models.TextField()
    action_recommendation = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self) -> str:
        return f"{self.description} · {self.amount}"


class BehaviorProfile(models.Model):
    profile_type = models.CharField(max_length=32, choices=ProfileType.choices, default=ProfileType.PLANEJADOR)
    summary = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.get_profile_type_display()

    @classmethod
    def current(cls) -> "BehaviorProfile":
        obj, _created = cls.objects.get_or_create(pk=1)
        return obj
