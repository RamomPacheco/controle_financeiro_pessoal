from rest_framework import serializers

from .models import Account, Budget, Category, Goal, Subscription, SubscriptionMember, Transaction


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


class SubscriptionMemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubscriptionMember
        fields = ["id", "name"]


class SubscriptionSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True, default=None)
    members = SubscriptionMemberSerializer(many=True, required=False)

    class Meta:
        model = Subscription
        fields = [
            "id",
            "name",
            "plan",
            "amount",
            "due_day",
            "category",
            "category_name",
            "reason",
            "is_active",
            "members",
            "created_at",
            "updated_at",
        ]

    def validate_due_day(self, value: int) -> int:
        if value < 1 or value > 31:
            raise serializers.ValidationError("Dia de cobrança deve ser entre 1 e 31.")
        return value

    def create(self, validated_data):
        members_data = validated_data.pop("members", [])
        subscription = Subscription.objects.create(**validated_data)
        self._sync_members(subscription, members_data)
        return subscription

    def update(self, instance, validated_data):
        members_data = validated_data.pop("members", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if members_data is not None:
            self._sync_members(instance, members_data)
        return instance

    @staticmethod
    def _sync_members(subscription, members_data):
        subscription.members.all().delete()
        SubscriptionMember.objects.bulk_create(
            [SubscriptionMember(subscription=subscription, name=m["name"]) for m in members_data if m.get("name", "").strip()]
        )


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
    progresso_pct = serializers.SerializerMethodField()

    class Meta:
        model = Goal
        fields = [
            "id",
            "name",
            "target_amount",
            "current_amount",
            "target_date",
            "priority",
            "is_active",
            "notes",
            "created_at",
            "progresso_pct",
        ]

    def get_progresso_pct(self, obj: Goal) -> float:
        target = float(obj.target_amount)
        if target <= 0:
            return 0.0
        return min(float(obj.current_amount) / target * 100, 100.0)
