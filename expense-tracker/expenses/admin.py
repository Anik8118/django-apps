"""Admin for the Expense Tracker."""
from django.contrib import admin

from .models import Budget, Category, Transaction


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'type', 'colour', 'transaction_count')
    list_filter = ('type',)
    search_fields = ('name',)

    def transaction_count(self, obj):
        return obj.transactions.count()
    transaction_count.short_description = 'Transactions'


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('title', 'type', 'amount', 'category', 'date',
                    'payment_method')
    list_filter = ('type', 'category', 'payment_method', 'date')
    search_fields = ('title', 'notes')
    date_hierarchy = 'date'


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = ('category', 'month', 'limit', 'spent', 'remaining',
                    'is_over_budget')
    list_filter = ('category', 'month')
    search_fields = ('category__name',)
    date_hierarchy = 'month'
