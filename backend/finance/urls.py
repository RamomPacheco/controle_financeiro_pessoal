from django.urls import path
from rest_framework.routers import DefaultRouter

from .auth_views import LoginView, LogoutView, MeView, RefreshView
from .bot_views import telegram_webhook
from .views import (
    AccountViewSet,
    BudgetViewSet,
    CategoryViewSet,
    GoalViewSet,
    SubscriptionViewSet,
    TransactionViewSet,
    dashboard_history,
    dashboard_summary,
)

router = DefaultRouter()
router.register("accounts", AccountViewSet, basename="account")
router.register("categories", CategoryViewSet, basename="category")
router.register("transactions", TransactionViewSet, basename="transaction")
router.register("budgets", BudgetViewSet, basename="budget")
router.register("subscriptions", SubscriptionViewSet, basename="subscription")
router.register("goals", GoalViewSet, basename="goal")

urlpatterns = [
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/refresh/", RefreshView.as_view(), name="auth-refresh"),
    path("auth/logout/", LogoutView.as_view(), name="auth-logout"),
    path("auth/me/", MeView.as_view(), name="auth-me"),
    path("dashboard/summary/", dashboard_summary, name="dashboard-summary"),
    path("dashboard/history/", dashboard_history, name="dashboard-history"),
    path("bot/telegram/webhook/", telegram_webhook, name="telegram-webhook"),
] + router.urls
