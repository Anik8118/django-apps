"""Views for the Expense Tracker."""
from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import BudgetForm, CategoryForm, TransactionForm
from .models import Budget, Category, Transaction


def _totals(queryset):
    """Income / expense / balance totals for a transaction queryset."""
    income = queryset.filter(type='income').aggregate(
        total=Sum('amount'))['total'] or Decimal('0')
    expense = queryset.filter(type='expense').aggregate(
        total=Sum('amount'))['total'] or Decimal('0')
    return income, expense, income - expense


def _by_category(queryset, type_filter=None):
    """Spending/income totals grouped by category name."""
    qs = queryset
    if type_filter:
        qs = qs.filter(type=type_filter)
    rows = (qs.values('category__name', 'category__colour')
              .annotate(total=Sum('amount'))
              .order_by('-total'))
    return rows


def dashboard(request):
    """Home page: totals, this month, spending by category, recent."""
    today = timezone.localdate()
    all_tx = Transaction.objects.all()
    total_income, total_expense, balance = _totals(all_tx)
    month_tx = all_tx.filter(date__year=today.year, date__month=today.month)
    month_income, month_expense, _ = _totals(month_tx)
    context = {
        'total_income': total_income,
        'total_expense': total_expense,
        'balance': balance,
        'month_income': month_income,
        'month_expense': month_expense,
        'month_name': today.strftime('%B %Y'),
        'spending_by_category': _by_category(month_tx, 'expense'),
        'income_by_category': _by_category(month_tx, 'income'),
        'recent_transactions': all_tx.select_related('category')[:10],
        'over_budgets': [
            b for b in Budget.objects.filter(
                month__year=today.year, month__month=today.month)
            .select_related('category') if b.is_over_budget],
    }
    return render(request, 'expenses/dashboard.html', context)


def transaction_list(request):
    """All transactions: search by title/notes, filter by category,
    type or month (YYYY-MM)."""
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '')
    type_filter = request.GET.get('type', '')
    month = request.GET.get('month', '')
    transactions = Transaction.objects.select_related('category')
    if query:
        transactions = transactions.filter(
            Q(title__icontains=query) | Q(notes__icontains=query))
    if category_id:
        transactions = transactions.filter(category_id=category_id)
    if type_filter in ('income', 'expense'):
        transactions = transactions.filter(type=type_filter)
    if month:
        try:
            year, mon = map(int, month.split('-'))
            transactions = transactions.filter(
                date__year=year, date__month=mon)
        except ValueError:
            month = ''
    income, expense, balance = _totals(transactions)
    context = {
        'transactions': transactions,
        'query': query,
        'categories': Category.objects.all(),
        'selected_category': category_id,
        'type_filter': type_filter,
        'month': month,
        'total_income': income,
        'total_expense': expense,
        'balance': balance,
    }
    return render(request, 'expenses/transaction_list.html', context)


def transaction_detail(request, pk):
    tx = get_object_or_404(Transaction, pk=pk)
    return render(request, 'expenses/transaction_detail.html',
                  {'transaction': tx})


def transaction_create(request):
    form = TransactionForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        tx = form.save()
        messages.success(
            request, f'{tx.get_type_display()} "{tx.title}" (৳{tx.amount}) added.')
        return redirect(tx)
    return render(request, 'expenses/transaction_form.html',
                  {'form': form, 'title': 'Add Transaction'})


def transaction_update(request, pk):
    tx = get_object_or_404(Transaction, pk=pk)
    form = TransactionForm(request.POST or None, instance=tx)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'"{tx.title}" updated.')
        return redirect(tx)
    return render(request, 'expenses/transaction_form.html',
                  {'form': form, 'title': f'Edit {tx.title}'})


def transaction_delete(request, pk):
    tx = get_object_or_404(Transaction, pk=pk)
    if request.method == 'POST':
        title = tx.title
        tx.delete()
        messages.success(request, f'"{title}" deleted.')
        return redirect('transaction_list')
    return render(request, 'expenses/transaction_confirm_delete.html',
                  {'transaction': tx})


def category_list(request):
    categories = Category.objects.all()
    return render(request, 'expenses/category_list.html',
                  {'categories': categories})


def category_create(request):
    form = CategoryForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        category = form.save()
        messages.success(request, f'Category "{category.name}" added.')
        return redirect('category_list')
    return render(request, 'expenses/category_form.html',
                  {'form': form, 'title': 'Add Category'})


def category_update(request, pk):
    category = get_object_or_404(Category, pk=pk)
    form = CategoryForm(request.POST or None, instance=category)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Category "{category.name}" updated.')
        return redirect('category_list')
    return render(request, 'expenses/category_form.html',
                  {'form': form, 'title': f'Edit {category.name}'})


def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        name = category.name
        category.delete()
        messages.success(request, f'Category "{name}" deleted.')
        return redirect('category_list')
    return render(request, 'expenses/category_confirm_delete.html',
                  {'category': category})


def monthly_summary(request):
    """Totals for one month, per category. Defaults to the current month."""
    today = timezone.localdate()
    try:
        year = int(request.GET.get('year', today.year))
        month = int(request.GET.get('month', today.month))
        if not 1 <= month <= 12:
            raise ValueError
    except ValueError:
        year, month = today.year, today.month
    month_tx = Transaction.objects.filter(date__year=year, date__month=month)
    income, expense, balance = _totals(month_tx)
    context = {
        'year': year,
        'month': month,
        'month_label': date(year, month, 1).strftime('%B %Y'),
        'total_income': income,
        'total_expense': expense,
        'balance': balance,
        'expense_by_category': _by_category(month_tx, 'expense'),
        'income_by_category': _by_category(month_tx, 'income'),
        'transactions': month_tx.select_related('category'),
        'prev_month': _shift_month(year, month, -1),
        'next_month': _shift_month(year, month, 1),
        'available_months': _available_months(),
    }
    return render(request, 'expenses/monthly_summary.html', context)


def _shift_month(year, month, delta):
    month += delta
    if month < 1:
        return year - 1, 12
    if month > 12:
        return year + 1, 1
    return year, month


def _available_months():
    """(year, month, label) for every month that has transactions."""
    months = (Transaction.objects.dates('date', 'month', order='DESC'))
    return [(d.year, d.month, d.strftime('%B %Y')) for d in months]


def budget_list(request):
    """Budgets, filterable by month (YYYY-MM). Shows spent vs limit."""
    month = request.GET.get('month', '')
    budgets = Budget.objects.select_related('category')
    if month:
        try:
            year, mon = map(int, month.split('-'))
            budgets = budgets.filter(month__year=year, month__month=mon)
        except ValueError:
            month = ''
    context = {
        'budgets': budgets,
        'month': month,
        'available_months': _available_months(),
    }
    return render(request, 'expenses/budget_list.html', context)


def budget_create(request):
    form = BudgetForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        budget = form.save()
        messages.success(
            request,
            f'Budget for {budget.category.name} set at ৳{budget.limit} '
            f'for {budget.month.strftime("%B %Y")}.')
        return redirect('budget_list')
    return render(request, 'expenses/budget_form.html',
                  {'form': form, 'title': 'Add Budget'})


def budget_update(request, pk):
    budget = get_object_or_404(Budget, pk=pk)
    form = BudgetForm(request.POST or None, instance=budget)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Budget updated.')
        return redirect('budget_list')
    return render(request, 'expenses/budget_form.html',
                  {'form': form, 'title': f'Edit Budget — {budget.category.name}'})


def budget_delete(request, pk):
    budget = get_object_or_404(Budget, pk=pk)
    if request.method == 'POST':
        label = str(budget)
        budget.delete()
        messages.success(request, f'Budget "{label}" deleted.')
        return redirect('budget_list')
    return render(request, 'expenses/budget_confirm_delete.html',
                  {'budget': budget})
