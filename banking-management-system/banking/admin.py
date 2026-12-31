"""Admin for the Banking Management System."""
from django.contrib import admin

from .models import Account, Branch, Customer, Loan, Transaction


class AccountInline(admin.TabularInline):
    model = Account
    extra = 0
    fields = ('account_number', 'account_type', 'balance',
              'is_active')
    readonly_fields = ('account_number', 'balance')
    show_change_link = True


class TransactionInline(admin.TabularInline):
    model = Transaction
    fk_name = 'account'
    extra = 0
    fields = ('transaction_type', 'amount', 'balance_after',
              'related_account', 'created_at')
    readonly_fields = ('balance_after', 'created_at')
    show_change_link = True


class LoanInline(admin.TabularInline):
    model = Loan
    extra = 0
    fields = ('loan_type', 'amount', 'interest_rate',
              'duration_months', 'status')
    show_change_link = True


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'phone', 'manager_name',
                    'is_active', 'account_count', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name', 'code', 'address', 'phone',
                     'manager_name')
    ordering = ('name',)
    inlines = [AccountInline]


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'email', 'nid',
                    'account_count', 'created_at')
    search_fields = ('name', 'phone', 'email', 'nid', 'address')
    ordering = ('name',)
    inlines = [AccountInline, LoanInline]


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ('account_number', 'customer', 'branch',
                    'account_type', 'balance_display', 'is_active',
                    'opened_at')
    list_filter = ('account_type', 'is_active', 'branch')
    search_fields = ('account_number', 'customer__name',
                     'customer__phone')
    ordering = ('-opened_at',)
    readonly_fields = ('account_number',)
    inlines = [TransactionInline, LoanInline]


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'account', 'transaction_type',
                    'amount_display', 'balance_after',
                    'related_account', 'created_at')
    list_filter = ('transaction_type', 'account__branch')
    search_fields = ('account__account_number',
                     'account__customer__name', 'description')
    date_hierarchy = 'created_at'
    ordering = ('-created_at',)
    readonly_fields = ('balance_after', 'created_at')


@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'customer', 'loan_type', 'amount',
                    'interest_rate', 'duration_months', 'status',
                    'created_at')
    list_filter = ('loan_type', 'status')
    search_fields = ('customer__name', 'customer__phone')
    date_hierarchy = 'created_at'
    ordering = ('-created_at',)
    readonly_fields = ('disbursed_at',)
