from django.contrib import admin

from .models import Account, Budget, Category, Transaction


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
