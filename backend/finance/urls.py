from django.urls import path
from rest_framework.routers import DefaultRouter

from .auth_views import LoginView, LogoutView, MeView, RefreshView
from .views import (
    AccountViewSet,
    BudgetViewSet,
    CategoryViewSet,
    GoalViewSet,
    PurchaseRequestViewSet,
    TransactionViewSet,
    behavior_profile,
    dashboard_history,
    dashboard_summary,
)

router = DefaultRouter()
router.register("accounts", AccountViewSet, basename="account")
router.register("categories", CategoryViewSet, basename="category")
router.register("transactions", TransactionViewSet, basename="transaction")
router.register("budgets", BudgetViewSet, basename="budget")
router.register("goals", GoalViewSet, basename="goal")
router.register("purchase-requests", PurchaseRequestViewSet, basename="purchase-request")

urlpatterns = [
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/refresh/", RefreshView.as_view(), name="auth-refresh"),
    path("auth/logout/", LogoutView.as_view(), name="auth-logout"),
    path("auth/me/", MeView.as_view(), name="auth-me"),
    path("dashboard/summary/", dashboard_summary, name="dashboard-summary"),
    path("dashboard/history/", dashboard_history, name="dashboard-history"),
    path("behavior-profile/", behavior_profile, name="behavior-profile"),
] + router.urls
