from django.conf import settings
from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.response import Response

from . import services
from .models import Account, Budget, Category, Goal, Subscription, Transaction, TransactionKind
from .serializers import (
    AccountSerializer,
    BudgetSerializer,
    CategorySerializer,
    GoalSerializer,
    InstallmentSeriesCreateSerializer,
    SubscriptionSerializer,
    TransactionSerializer,
)


def _notify_if_threshold_crossed(transaction, *, exclude_saved: bool = False) -> None:
    if transaction.kind != TransactionKind.EXPENSE or transaction.category_id is None:
        return
    year, month = transaction.occurred_on.year, transaction.occurred_on.month
    crossed = services.budget_threshold_crossed(
        transaction.category_id,
        year,
        month,
        transaction.amount,
        exclude_transaction_id=transaction.id if exclude_saved else None,
    )
    if crossed is None:
        return
    chat_id = settings.TELEGRAM_ALLOWED_CHAT_ID
    if not chat_id:
        return
    alert = next(
        (a for a in services.budget_alerts(year, month) if a["categoria"] == transaction.category.name),
        None,
    )
    if alert is None:
        return
    from . import telegram_bot

    telegram_bot.send_message(chat_id, alert["mensagem"])


class AccountViewSet(viewsets.ModelViewSet):
    queryset = Account.objects.all()
    serializer_class = AccountSerializer

    @action(detail=True, methods=["get"])
    def balance(self, request, pk=None):
        account = self.get_object()
        return Response({"account_id": account.id, "balance": services.account_balance(account)})


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def get_queryset(self):
        qs = super().get_queryset()
        kind = self.request.query_params.get("kind")
        if kind:
            qs = qs.filter(kind=kind)
        return qs


class TransactionViewSet(viewsets.ModelViewSet):
    queryset = Transaction.objects.select_related("account", "category").all()
    serializer_class = TransactionSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        year = self.request.query_params.get("year")
        month = self.request.query_params.get("month")
        account_id = self.request.query_params.get("account_id")
        if year and month:
            start, end = services.month_bounds(int(year), int(month))
            qs = qs.filter(occurred_on__gte=start, occurred_on__lte=end)
        if account_id:
            qs = qs.filter(account_id=account_id)
        return qs

    def perform_create(self, serializer):
        transaction = serializer.save()
        _notify_if_threshold_crossed(transaction, exclude_saved=True)

    @action(detail=False, methods=["get"])
    def recent(self, request):
        limit = min(max(int(request.query_params.get("limit", 15)), 1), 50)
        qs = self.get_queryset()[:limit]
        return Response(TransactionSerializer(qs, many=True).data)

    @action(detail=False, methods=["post"], url_path="installments")
    def create_installments(self, request):
        serializer = InstallmentSeriesCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        group_id, created = services.add_installment_series(
            account=data["account"],
            category=data.get("category"),
            total_amount=data["total_amount"],
            kind=data["kind"],
            first_date=data["first_date"],
            num_installments=data["num_installments"],
            description=data.get("description"),
        )
        first_installment = next((t for t in created if t.occurred_on == data["first_date"]), None)
        if first_installment is not None:
            _notify_if_threshold_crossed(first_installment, exclude_saved=True)
        return Response(
            {
                "installment_group_id": group_id,
                "transactions": TransactionSerializer(created, many=True).data,
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=["delete"], url_path=r"installments/(?P<group_id>[0-9a-fA-F-]+)")
    def delete_installments(self, request, group_id=None):
        removed = services.delete_installment_group(group_id)
        return Response({"removed": removed})


class SubscriptionViewSet(viewsets.ModelViewSet):
    queryset = Subscription.objects.select_related("category").prefetch_related("members").all()
    serializer_class = SubscriptionSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        active = self.request.query_params.get("active")
        if active is not None:
            qs = qs.filter(is_active=active.lower() in ("1", "true", "t", "yes"))
        return qs


class BudgetViewSet(viewsets.ModelViewSet):
    queryset = Budget.objects.select_related("category").all()
    serializer_class = BudgetSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        year = self.request.query_params.get("year")
        month = self.request.query_params.get("month")
        if year:
            qs = qs.filter(year=year)
        if month:
            qs = qs.filter(month=month)
        return qs


class GoalViewSet(viewsets.ModelViewSet):
    queryset = Goal.objects.all()
    serializer_class = GoalSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        active = self.request.query_params.get("active")
        if active is not None:
            qs = qs.filter(is_active=active.lower() in ("1", "true", "t", "yes"))
        return qs


@api_view(["GET"])
def dashboard_summary(request):
    year = int(request.query_params.get("year"))
    month = int(request.query_params.get("month"))

    ms = services.month_summary(year, month)
    return Response(
        {
            "year": year,
            "month": month,
            "kpis": {
                "saldo_consolidado": services.total_balance_all_accounts(),
                "receitas_mes": ms.income,
                "despesas_mes": ms.expense,
                "resultado_mes": ms.balance_flow,
            },
            "despesas_por_categoria": services.expense_by_category_month(year, month),
            "receitas_por_categoria": services.income_by_category_month(year, month),
            "serie_diaria": services.daily_net_series(year, month),
            "orcamento_vs_realizado": services.budgets_vs_actual(year, month),
            "alertas": services.budget_alerts(year, month),
            "parcelamentos_no_mes": services.installment_activity_in_month(year, month),
            "ultimas_transacoes": TransactionSerializer(services.recent_transactions(12), many=True).data,
        }
    )


@api_view(["GET"])
def dashboard_history(request):
    months = int(request.query_params.get("months", 6))
    return Response(services.last_n_months_summaries(months))
