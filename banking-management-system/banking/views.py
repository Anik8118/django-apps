"""Views for the Banking Management System."""
from decimal import Decimal

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Q, Sum
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (AccountForm, BranchForm, CustomerForm,
                    DepositForm, LoanForm, TransferForm,
                    WithdrawForm)
from .models import Account, Branch, Customer, Loan, Transaction


def dashboard(request):
    """Home page: totals, today's transactions and balances."""
    today = timezone.localdate()
    branches = Branch.objects.all()
    customers = Customer.objects.all()
    accounts = Account.objects.select_related('customer', 'branch')
    transactions = Transaction.objects.select_related(
        'account__customer', 'related_account')
    loans = Loan.objects.select_related('customer')
    total_balance = accounts.aggregate(
        total=Sum('balance'))['total'] or Decimal('0.00')
    todays_transactions = transactions.filter(created_at__date=today)
    context = {
        'total_branches': branches.count(),
        'total_customers': customers.count(),
        'total_accounts': accounts.count(),
        'active_accounts': accounts.filter(is_active=True).count(),
        'total_balance': total_balance,
        'balance_display': f'৳{total_balance:,.0f}',
        'total_transactions': transactions.count(),
        'todays_transactions': todays_transactions.count(),
        'todays_deposits': sum(
            (t.amount for t in todays_transactions
             if t.transaction_type == 'deposit'),
            Decimal('0.00')),
        'todays_withdrawals': sum(
            (t.amount for t in todays_transactions
             if t.transaction_type == 'withdrawal'),
            Decimal('0.00')),
        'total_loans': loans.count(),
        'active_loans': loans.filter(
            status__in=Loan.ACTIVE_STATUSES).count(),
        'total_loan_amount': loans.filter(
            status__in=Loan.ACTIVE_STATUSES).aggregate(
            total=Sum('amount'))['total'] or Decimal('0.00'),
        'accounts_by_type': [
            (label, accounts.filter(account_type=value).count())
            for value, label in Account.ACCOUNT_TYPE_CHOICES],
        'transactions_by_type': [
            (label, transactions.filter(
                transaction_type=value).count())
            for value, label in Transaction.TRANSACTION_TYPE_CHOICES],
        'loans_by_type': [
            (label, loans.filter(loan_type=value).count())
            for value, label in Loan.LOAN_TYPE_CHOICES
            if loans.filter(loan_type=value).exists()],
        'recent_transactions': transactions.order_by(
            '-created_at')[:8],
        'recent_accounts': accounts.order_by('-opened_at')[:5],
        'recent_customers': customers.order_by('-created_at')[:5],
        'recent_loans': loans.order_by('-created_at')[:5],
        'today': today,
    }
    return render(request, 'banking/dashboard.html', context)


def _delete(request, obj, template, redirect_name, label):
    """Shared delete-confirm view."""
    if request.method == 'POST':
        try:
            obj.delete()
        except ProtectedError:
            messages.error(
                request,
                f'{label} cannot be deleted — it is still in use.')
            return redirect(obj)
        messages.success(request, f'{label} deleted.')
        return redirect(redirect_name)
    return render(request, template, {'object': obj})


# ---- Branches ----------------------------------------------------

def branch_list(request):
    query = request.GET.get('q', '').strip()
    branches = Branch.objects.all()
    if query:
        branches = branches.filter(
            Q(name__icontains=query)
            | Q(code__icontains=query)
            | Q(address__icontains=query)
            | Q(phone__icontains=query))
    context = {'branches': branches, 'query': query}
    return render(request, 'banking/branch_list.html', context)


def branch_detail(request, pk):
    branch = get_object_or_404(Branch, pk=pk)
    context = {
        'branch': branch,
        'accounts': branch.accounts.select_related(
            'customer').order_by('-opened_at'),
        'customers': Customer.objects.filter(
            accounts__branch=branch).distinct(),
    }
    return render(request, 'banking/branch_detail.html', context)


def branch_create(request):
    form = BranchForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        branch = form.save()
        messages.success(request, f'Branch "{branch.name}" added.')
        return redirect(branch)
    return render(request, 'banking/branch_form.html',
                  {'form': form, 'title': 'Add Branch'})


def branch_update(request, pk):
    branch = get_object_or_404(Branch, pk=pk)
    form = BranchForm(request.POST or None, instance=branch)
    if request.method == 'POST' and form.is_valid():
        branch = form.save()
        messages.success(request, f'Branch "{branch.name}" updated.')
        return redirect(branch)
    return render(request, 'banking/branch_form.html',
                  {'form': form, 'title': f'Edit {branch.name}'})


def branch_delete(request, pk):
    branch = get_object_or_404(Branch, pk=pk)
    return _delete(request, branch, 'banking/branch_confirm_delete.html',
                   'branch_list', f'Branch "{branch.name}"')


# ---- Customers ---------------------------------------------------

def customer_list(request):
    query = request.GET.get('q', '').strip()
    customers = Customer.objects.all()
    if query:
        customers = customers.filter(
            Q(name__icontains=query)
            | Q(phone__icontains=query)
            | Q(email__icontains=query)
            | Q(nid__icontains=query))
    context = {'customers': customers, 'query': query}
    return render(request, 'banking/customer_list.html', context)


def customer_detail(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    context = {
        'customer': customer,
        'accounts': customer.accounts.select_related('branch'),
        'loans': customer.loans.select_related('account'),
        'transactions': Transaction.objects.filter(
            account__customer=customer).select_related(
            'account', 'related_account').order_by('-created_at')[:10],
    }
    return render(request, 'banking/customer_detail.html', context)


def customer_create(request):
    form = CustomerForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        customer = form.save()
        messages.success(
            request, f'Customer "{customer.name}" registered.')
        return redirect(customer)
    return render(request, 'banking/customer_form.html',
                  {'form': form, 'title': 'Register Customer'})


def customer_update(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    form = CustomerForm(request.POST or None, instance=customer)
    if request.method == 'POST' and form.is_valid():
        customer = form.save()
        messages.success(
            request, f'Customer "{customer.name}" updated.')
        return redirect(customer)
    return render(request, 'banking/customer_form.html',
                  {'form': form, 'title': f'Edit {customer.name}'})


def customer_delete(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    return _delete(request, customer,
                   'banking/customer_confirm_delete.html',
                   'customer_list', f'Customer "{customer.name}"')


# ---- Accounts ----------------------------------------------------

def account_list(request):
    query = request.GET.get('q', '').strip()
    account_type = request.GET.get('type', '')
    branch_id = request.GET.get('branch', '')
    accounts = Account.objects.select_related('customer', 'branch')
    if query:
        accounts = accounts.filter(
            Q(account_number__icontains=query)
            | Q(customer__name__icontains=query)
            | Q(customer__phone__icontains=query))
    if account_type in dict(Account.ACCOUNT_TYPE_CHOICES):
        accounts = accounts.filter(account_type=account_type)
    if branch_id.isdigit():
        accounts = accounts.filter(branch_id=int(branch_id))
    context = {
        'accounts': accounts,
        'query': query,
        'type_choices': Account.ACCOUNT_TYPE_CHOICES,
        'type_filter': account_type,
        'branches': Branch.objects.all(),
        'branch_filter': branch_id,
    }
    return render(request, 'banking/account_list.html', context)


def account_detail(request, pk):
    account = get_object_or_404(
        Account.objects.select_related('customer', 'branch'), pk=pk)
    context = {
        'account': account,
        'transactions': account.transactions.select_related(
            'related_account').order_by('-created_at'),
        'loans': account.loans.select_related('customer'),
    }
    return render(request, 'banking/account_detail.html', context)


def account_create(request, customer_pk=None, branch_pk=None):
    customer = branch = None
    if customer_pk:
        customer = get_object_or_404(Customer, pk=customer_pk)
    if branch_pk:
        branch = get_object_or_404(Branch, pk=branch_pk)
    form = AccountForm(request.POST or None,
                       customer=customer, branch=branch)
    if request.method == 'POST' and form.is_valid():
        account = form.save()
        messages.success(
            request,
            f'Account {account.account_number} opened for '
            f'{account.customer.name}.')
        return redirect(account)
    return render(request, 'banking/account_form.html',
                  {'form': form, 'title': 'Open Account'})


def account_update(request, pk):
    account = get_object_or_404(Account, pk=pk)
    form = AccountForm(request.POST or None, instance=account)
    if request.method == 'POST' and form.is_valid():
        account = form.save()
        messages.success(
            request, f'Account {account.account_number} updated.')
        return redirect(account)
    return render(request, 'banking/account_form.html',
                  {'form': form,
                   'title': f'Edit Account {account.account_number}'})


def account_delete(request, pk):
    account = get_object_or_404(Account, pk=pk)
    return _delete(request, account,
                   'banking/account_confirm_delete.html',
                   'account_list',
                   f'Account {account.account_number}')


# ---- Transactions ------------------------------------------------

def transaction_list(request):
    query = request.GET.get('q', '').strip()
    txn_type = request.GET.get('type', '')
    transactions = Transaction.objects.select_related(
        'account__customer', 'related_account')
    if query:
        transactions = transactions.filter(
            Q(account__account_number__icontains=query)
            | Q(account__customer__name__icontains=query)
            | Q(description__icontains=query))
    if txn_type in dict(Transaction.TRANSACTION_TYPE_CHOICES):
        transactions = transactions.filter(transaction_type=txn_type)
    context = {
        'transactions': transactions,
        'query': query,
        'type_choices': Transaction.TRANSACTION_TYPE_CHOICES,
        'type_filter': txn_type,
    }
    return render(request, 'banking/transaction_list.html', context)


def transaction_detail(request, pk):
    txn = get_object_or_404(
        Transaction.objects.select_related(
            'account__customer', 'account__branch',
            'related_account__customer'), pk=pk)
    return render(request, 'banking/transaction_detail.html',
                  {'transaction': txn})


def deposit_create(request, account_pk=None):
    account = None
    if account_pk:
        account = get_object_or_404(Account, pk=account_pk)
    form = DepositForm(request.POST or None, account=account)
    if request.method == 'POST' and form.is_valid():
        target = form.cleaned_data['account']
        amount = form.cleaned_data['amount']
        description = form.cleaned_data['description']
        try:
            target.deposit(amount, description)
        except ValidationError as exc:
            form.add_error(None, exc.message)
        else:
            messages.success(
                request,
                f'৳{amount:,.0f} deposited to '
                f'{target.account_number}. New balance: '
                f'{target.balance_display}.')
            return redirect(target)
    return render(request, 'banking/deposit_form.html',
                  {'form': form, 'title': 'Deposit Money'})


def withdraw_create(request, account_pk=None):
    account = None
    if account_pk:
        account = get_object_or_404(Account, pk=account_pk)
    form = WithdrawForm(request.POST or None, account=account)
    if request.method == 'POST' and form.is_valid():
        target = form.cleaned_data['account']
        amount = form.cleaned_data['amount']
        description = form.cleaned_data['description']
        try:
            target.withdraw(amount, description)
        except ValidationError as exc:
            form.add_error(None, exc.message)
        else:
            messages.success(
                request,
                f'৳{amount:,.0f} withdrawn from '
                f'{target.account_number}. New balance: '
                f'{target.balance_display}.')
            return redirect(target)
    return render(request, 'banking/withdraw_form.html',
                  {'form': form, 'title': 'Withdraw Money'})


def transfer_create(request, account_pk=None):
    account = None
    if account_pk:
        account = get_object_or_404(Account, pk=account_pk)
    form = TransferForm(request.POST or None, account=account)
    if request.method == 'POST' and form.is_valid():
        source = form.cleaned_data['from_account']
        destination = form.cleaned_data['to_account']
        amount = form.cleaned_data['amount']
        description = form.cleaned_data['description']
        try:
            source.transfer_to(destination, amount, description)
        except ValidationError as exc:
            form.add_error(None, exc.message)
        else:
            messages.success(
                request,
                f'৳{amount:,.0f} transferred from '
                f'{source.account_number} to '
                f'{destination.account_number}.')
            return redirect(source)
    return render(request, 'banking/transfer_form.html',
                  {'form': form, 'title': 'Transfer Money'})


# ---- Loans -------------------------------------------------------

def loan_list(request):
    query = request.GET.get('q', '').strip()
    loan_type = request.GET.get('type', '')
    status = request.GET.get('status', '')
    loans = Loan.objects.select_related('customer', 'account')
    if query:
        loans = loans.filter(
            Q(customer__name__icontains=query)
            | Q(customer__phone__icontains=query))
    if loan_type in dict(Loan.LOAN_TYPE_CHOICES):
        loans = loans.filter(loan_type=loan_type)
    if status in dict(Loan.STATUS_CHOICES):
        loans = loans.filter(status=status)
    context = {
        'loans': loans,
        'query': query,
        'type_choices': Loan.LOAN_TYPE_CHOICES,
        'type_filter': loan_type,
        'status_choices': Loan.STATUS_CHOICES,
        'status_filter': status,
    }
    return render(request, 'banking/loan_list.html', context)


def loan_detail(request, pk):
    loan = get_object_or_404(
        Loan.objects.select_related('customer', 'account'), pk=pk)
    return render(request, 'banking/loan_detail.html',
                  {'loan': loan})


def loan_create(request, customer_pk=None):
    customer = None
    if customer_pk:
        customer = get_object_or_404(Customer, pk=customer_pk)
    form = LoanForm(request.POST or None, customer=customer)
    if request.method == 'POST' and form.is_valid():
        loan = form.save()
        messages.success(
            request,
            f'{loan.get_loan_type_display()} of '
            f'৳{loan.amount:,.0f} applied for {loan.customer.name}.')
        return redirect(loan)
    return render(request, 'banking/loan_form.html',
                  {'form': form, 'title': 'Apply for Loan'})


def loan_update(request, pk):
    loan = get_object_or_404(Loan, pk=pk)
    form = LoanForm(request.POST or None, instance=loan)
    if request.method == 'POST' and form.is_valid():
        loan = form.save()
        messages.success(request, 'Loan updated.')
        return redirect(loan)
    return render(request, 'banking/loan_form.html',
                  {'form': form, 'title': f'Edit Loan #{loan.pk}'})


def loan_delete(request, pk):
    loan = get_object_or_404(Loan, pk=pk)
    return _delete(request, loan, 'banking/loan_confirm_delete.html',
                   'loan_list', f'Loan #{loan.pk}')


def loan_mark(request, pk, result):
    """Move a loan to a new status: approve, activate, close or
    reject. Pending -> Approved/Rejected; Approved -> Active;
    Active -> Closed."""
    loan = get_object_or_404(Loan, pk=pk)
    allowed = {
        'pending': ['approved', 'rejected'],
        'approved': ['active', 'rejected'],
        'active': ['closed'],
        'closed': [],
        'rejected': [],
    }
    if result not in allowed.get(loan.status, []):
        messages.error(
            request,
            f'A {loan.get_status_display()} loan cannot be '
            f'moved to {dict(Loan.STATUS_CHOICES).get(result, result)}.')
        return redirect(loan)
    loan.status = result
    loan.save()
    messages.success(
        request,
        f'Loan #{loan.pk} is now {loan.get_status_display()}.')
    return redirect(loan)
