from rest_framework import serializers

from . import analysis
from .models import Account, BehaviorProfile, Budget, Category, Goal, PurchaseRequest, Transaction


class AccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = Account
        fields = ["id", "name", "account_type", "initial_balance", "institution", "created_at"]


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "kind", "color"]

    def validate_name(self, value: str) -> str:
        nm = value.strip()
        if not nm:
            raise serializers.ValidationError("Nome da categoria não pode ser vazio.")
        qs = Category.objects.filter(name__iexact=nm)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(f"Já existe uma categoria chamada '{nm}'.")
        return nm


class TransactionSerializer(serializers.ModelSerializer):
    account_name = serializers.CharField(source="account.name", read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True, default=None)

    class Meta:
        model = Transaction
        fields = [
            "id",
            "account",
            "account_name",
            "category",
            "category_name",
            "amount",
            "kind",
            "occurred_on",
            "description",
            "created_at",
            "installment_group_id",
            "installment_n",
            "installment_of",
        ]
        read_only_fields = ["installment_group_id", "installment_n", "installment_of"]

    def validate(self, attrs):
        category = attrs.get("category", getattr(self.instance, "category", None))
        kind = attrs.get("kind", getattr(self.instance, "kind", None))
        if category is not None and kind is not None and category.kind != kind:
            raise serializers.ValidationError(
                f"Categoria '{category.name}' é do tipo {category.kind}, mas a transação é {kind}."
            )
        return attrs


class InstallmentSeriesCreateSerializer(serializers.Serializer):
    account = serializers.PrimaryKeyRelatedField(queryset=Account.objects.all())
    category = serializers.PrimaryKeyRelatedField(queryset=Category.objects.all(), required=False, allow_null=True)
    total_amount = serializers.DecimalField(max_digits=14, decimal_places=2)
    kind = serializers.ChoiceField(choices=Transaction._meta.get_field("kind").choices)
    first_date = serializers.DateField()
    num_installments = serializers.IntegerField(min_value=1, max_value=60)
    description = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    def validate(self, attrs):
        category = attrs.get("category")
        if category is not None and category.kind != attrs["kind"]:
            raise serializers.ValidationError(
                f"Categoria '{category.name}' é do tipo {category.kind}, mas a transação é {attrs['kind']}."
            )
        return attrs


class BudgetSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = Budget
        fields = ["id", "category", "category_name", "year", "month", "amount_limit"]

    def get_unique_together_validators(self):
        # POST é upsert por design (create() usa update_or_create) — a constraint
        # do model já garante unicidade no banco, não precisa do validator do DRF
        # rejeitando o "duplicado" antes de chegar no create().
        return []

    def create(self, validated_data):
        obj, _created = Budget.objects.update_or_create(
            category=validated_data["category"],
            year=validated_data["year"],
            month=validated_data["month"],
            defaults={"amount_limit": validated_data["amount_limit"]},
        )
        return obj


class GoalSerializer(serializers.ModelSerializer):
    pct_complete = serializers.SerializerMethodField()

    class Meta:
        model = Goal
        fields = [
            "id",
            "name",
            "target_amount",
            "current_amount",
            "target_date",
            "monthly_contribution",
            "pct_complete",
            "created_at",
        ]

    def get_pct_complete(self, obj: Goal) -> float:
        if obj.target_amount <= 0:
            return 0.0
        return min(float(obj.current_amount / obj.target_amount * 100), 100.0)


class PurchaseRequestSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True, default=None)
    goal_name = serializers.CharField(source="goal.name", read_only=True, default=None)

    class Meta:
        model = PurchaseRequest
        fields = [
            "id",
            "description",
            "amount",
            "category",
            "category_name",
            "justification",
            "justification_category",
            "goal",
            "goal_name",
            "verdict",
            "impact_text",
            "profile_reading",
            "action_recommendation",
            "created_at",
        ]
        read_only_fields = [
            "justification_category",
            "goal",
            "verdict",
            "impact_text",
            "profile_reading",
            "action_recommendation",
        ]


class PurchaseRequestCreateSerializer(serializers.Serializer):
    description = serializers.CharField(max_length=200)
    amount = serializers.DecimalField(max_digits=14, decimal_places=2)
    category = serializers.PrimaryKeyRelatedField(queryset=Category.objects.all(), required=False, allow_null=True)
    justification = serializers.CharField(required=False, allow_blank=True)
    goal = serializers.PrimaryKeyRelatedField(queryset=Goal.objects.all(), required=False, allow_null=True)

    def create(self, validated_data) -> PurchaseRequest:
        result = analysis.analyze_purchase(
            description=validated_data["description"],
            amount=validated_data["amount"],
            category=validated_data.get("category"),
            justification=validated_data.get("justification", ""),
            goal=validated_data.get("goal"),
        )
        return PurchaseRequest.objects.create(
            description=validated_data["description"],
            amount=validated_data["amount"],
            category=validated_data.get("category"),
            justification=validated_data.get("justification", ""),
            justification_category=result["justification_category"],
            goal=result["goal"],
            verdict=result["verdict"],
            impact_text=result["impact_text"],
            profile_reading=result["profile_reading"],
            action_recommendation=result["action_recommendation"],
        )


class BehaviorProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = BehaviorProfile
        fields = ["profile_type", "summary", "updated_at"]
