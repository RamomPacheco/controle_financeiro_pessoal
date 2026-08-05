from django.contrib import admin

from .models import Account, BehaviorProfile, Budget, Category, Goal, PurchaseRequest, Transaction


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ("name", "account_type", "initial_balance", "institution", "created_at")
    list_filter = ("account_type",)
    search_fields = ("name", "institution")


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "kind", "color")
    list_filter = ("kind",)
    search_fields = ("name",)


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        "occurred_on",
        "account",
        "category",
        "kind",
        "amount",
        "installment_n",
        "installment_of",
    )
    list_filter = ("kind", "account", "category")
    search_fields = ("description",)
    date_hierarchy = "occurred_on"


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = ("category", "year", "month", "amount_limit")
    list_filter = ("year", "month")


@admin.register(Goal)
class GoalAdmin(admin.ModelAdmin):
    list_display = ("name", "target_amount", "current_amount", "target_date", "monthly_contribution")
    search_fields = ("name",)


@admin.register(PurchaseRequest)
class PurchaseRequestAdmin(admin.ModelAdmin):
    list_display = ("description", "amount", "justification_category", "verdict", "goal", "created_at")
    list_filter = ("justification_category", "verdict")
    search_fields = ("description", "justification")
    date_hierarchy = "created_at"


@admin.register(BehaviorProfile)
class BehaviorProfileAdmin(admin.ModelAdmin):
    list_display = ("profile_type", "updated_at")
