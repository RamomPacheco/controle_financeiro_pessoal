from django.contrib import admin

from .models import Account, Budget, Category, Goal, Subscription, SubscriptionMember, Transaction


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


class SubscriptionMemberInline(admin.TabularInline):
    model = SubscriptionMember
    extra = 1


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("name", "plan", "amount", "due_day", "category", "is_active")
    list_filter = ("is_active", "category")
    search_fields = ("name", "plan", "reason")
    inlines = [SubscriptionMemberInline]


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = ("category", "year", "month", "amount_limit")
    list_filter = ("year", "month")


@admin.register(Goal)
class GoalAdmin(admin.ModelAdmin):
    list_display = ("name", "target_amount", "current_amount", "target_date", "priority", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "notes")
