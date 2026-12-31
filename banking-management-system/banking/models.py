"""Models for the Banking Management System.

All money is in Bangladeshi Taka (BDT / ৳).

Business rules (enforced here and covered by tests):
- a transaction amount must be positive
- a withdrawal or a transfer cannot be larger than the
  available balance — no overdraft is allowed
- a transfer's source and destination accounts must differ
- every account has a unique account number (auto-generated
  when an account is opened)
- a loan amount must be positive and its interest rate cannot
  be negative
- transactions can only happen on an active account
- a branch code is unique; a customer's NID is unique
"""
import random
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction as db_transaction
from django.urls import reverse
from django.utils import timezone


class Branch(models.Model):
    """A bank branch, e.g. Dhanmondi, Mirpur, Chattogram."""
    name = models.CharField(max_length=150)
    code = models.CharField(
        max_length=20, unique=True,
        help_text='Unique branch code, e.g. DHK-001')
    address = models.TextField()
    phone = models.CharField(max_length=20)
    manager_name = models.CharField(
        max_length=150, blank=True,
        help_text='Branch manager')
    is_active = models.BooleanField(
        default=True,
        help_text='Only active branches can open new accounts')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.code})'

    def get_absolute_url(self):
        return reverse('branch_detail', args=[self.pk])

    @property
    def customer_count(self):
        return Customer.objects.filter(
            accounts__branch=self).distinct().count()

    @property
    def account_count(self):
        return self.accounts.count()

    @property
    def total_deposits(self):
        return sum((account.balance for account in self.accounts.all()),
                   Decimal('0.00'))

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Customer(models.Model):
    """A bank customer who can hold accounts and take loans."""
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    address = models.TextField()
    nid = models.CharField(
        max_length=20, unique=True, null=True, blank=True,
        help_text='National ID number — unique when given')
    date_of_birth = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.phone})'

    def get_absolute_url(self):
        return reverse('customer_detail', args=[self.pk])

    @property
    def account_count(self):
        return self.accounts.count()

    @property
    def total_balance(self):
        return sum((account.balance for account in self.accounts.all()),
                   Decimal('0.00'))

    @property
    def active_loan_count(self):
        return self.loans.filter(status__in=('approved', 'active')).count()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Account(models.Model):
    """A bank account held by a customer at a branch."""
    ACCOUNT_TYPE_CHOICES = [
        ('savings', 'Savings'),
        ('current', 'Current'),
        ('fixed_deposit', 'Fixed Deposit'),
    ]
    account_number = models.CharField(
        max_length=20, unique=True, blank=True,
        help_text='Unique account number — generated '
                  'automatically when the account is opened')
    customer = models.ForeignKey(
        Customer, on_delete=models.PROTECT,
        related_name='accounts')
    branch = models.ForeignKey(
        Branch, on_delete=models.PROTECT,
        related_name='accounts')
    account_type = models.CharField(
        max_length=20, choices=ACCOUNT_TYPE_CHOICES,
        default='savings')
    balance = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Balance in BDT — can never go below zero')
    is_active = models.BooleanField(
        default=True,
        help_text='Only active accounts can transact')
    opened_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-opened_at']

    def __str__(self):
        return (f'{self.account_number} — {self.customer.name} '
                f'({self.get_account_type_display()})')

    def get_absolute_url(self):
        return reverse('account_detail', args=[self.pk])

    @property
    def balance_display(self):
        return f'৳{self.balance:,.0f}'

    @property
    def transaction_count(self):
        return self.transactions.count()

    @staticmethod
    def _generate_account_number():
        """A 10-digit account number starting with 1."""
        while True:
            number = '1' + ''.join(
                str(random.randint(0, 9)) for _ in range(9))
            if not Account.objects.filter(
                    account_number=number).exists():
                return number

    def clean(self):
        if self.balance is not None and self.balance < 0:
            raise ValidationError(
                'An account balance can never be negative.')

    def save(self, *args, **kwargs):
        if not self.account_number:
            self.account_number = self._generate_account_number()
        self.full_clean()
        super().save(*args, **kwargs)

    def _check_amount(self, amount):
        amount = Decimal(amount)
        if amount <= 0:
            raise ValidationError(
                'The amount must be greater than zero.')
        if not self.is_active:
            raise ValidationError(
                'This account is not active — transactions are '
                'not allowed on it.')
        return amount

    def deposit(self, amount, description=''):
        """Add money to the account and record the transaction."""
        amount = self._check_amount(amount)
        with db_transaction.atomic():
            account = Account.objects.select_for_update().get(pk=self.pk)
            account.balance += amount
            account.save(update_fields=['balance'])
            Transaction.objects.create(
                account=account, transaction_type='deposit',
                amount=amount, balance_after=account.balance,
                description=description or 'Cash deposit')
            self.balance = account.balance
        return self.balance

    def withdraw(self, amount, description=''):
        """Take money out — never more than the balance."""
        amount = self._check_amount(amount)
        with db_transaction.atomic():
            account = Account.objects.select_for_update().get(pk=self.pk)
            if amount > account.balance:
                raise ValidationError(
                    'Insufficient balance — a withdrawal cannot '
                    'be larger than the available balance. No '
                    'overdraft is allowed.')
            account.balance -= amount
            account.save(update_fields=['balance'])
            Transaction.objects.create(
                account=account, transaction_type='withdrawal',
                amount=amount, balance_after=account.balance,
                description=description or 'Cash withdrawal')
            self.balance = account.balance
        return self.balance

    def transfer_to(self, destination, amount, description=''):
        """Move money to another account — source and destination
        must differ, and the amount cannot exceed the balance."""
        amount = self._check_amount(amount)
        if destination is None:
            raise ValidationError('Choose a destination account.')
        if self.pk == destination.pk:
            raise ValidationError(
                'The source and destination accounts must be '
                'different.')
        if not destination.is_active:
            raise ValidationError(
                'The destination account is not active.')
        with db_transaction.atomic():
            first, second = sorted(
                [self.pk, destination.pk])
            locked = {account.pk: account for account in
                      Account.objects.select_for_update().filter(
                          pk__in=[first, second])}
            source = locked[self.pk]
            target = locked[destination.pk]
            if amount > source.balance:
                raise ValidationError(
                    'Insufficient balance — a transfer cannot '
                    'be larger than the available balance. No '
                    'overdraft is allowed.')
            source.balance -= amount
            target.balance += amount
            source.save(update_fields=['balance'])
            target.save(update_fields=['balance'])
            Transaction.objects.create(
                account=source, transaction_type='transfer_out',
                amount=amount, balance_after=source.balance,
                related_account=target,
                description=description or
                f'Transfer to {target.account_number}')
            Transaction.objects.create(
                account=target, transaction_type='transfer_in',
                amount=amount, balance_after=target.balance,
                related_account=source,
                description=description or
                f'Transfer from {source.account_number}')
            self.balance = source.balance
            destination.balance = target.balance
        return self.balance


class Transaction(models.Model):
    """One movement of money on an account."""
    TRANSACTION_TYPE_CHOICES = [
        ('deposit', 'Deposit'),
        ('withdrawal', 'Withdrawal'),
        ('transfer_in', 'Transfer In'),
        ('transfer_out', 'Transfer Out'),
    ]
    account = models.ForeignKey(
        Account, on_delete=models.PROTECT,
        related_name='transactions')
    transaction_type = models.CharField(
        max_length=20, choices=TRANSACTION_TYPE_CHOICES)
    amount = models.DecimalField(
        max_digits=12, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text='Amount in BDT — must be greater than zero')
    balance_after = models.DecimalField(
        max_digits=12, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Account balance right after this transaction')
    related_account = models.ForeignKey(
        Account, on_delete=models.SET_NULL,
        related_name='related_transactions',
        null=True, blank=True,
        help_text='The other account in a transfer')
    description = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return (f'{self.get_transaction_type_display()} '
                f'৳{self.amount:,.0f} — {self.account.account_number}')

    def get_absolute_url(self):
        return reverse('transaction_detail', args=[self.pk])

    @property
    def amount_display(self):
        return f'৳{self.amount:,.0f}'

    @property
    def is_credit(self):
        return self.transaction_type in ('deposit', 'transfer_in')

    def clean(self):
        if self.amount is not None and self.amount <= 0:
            raise ValidationError(
                'A transaction amount must be greater than zero.')
        if (self.balance_after is not None
                and self.balance_after < 0):
            raise ValidationError(
                'The balance after a transaction can never be '
                'negative.')
        if self.transaction_type in ('transfer_in', 'transfer_out') \
                and not self.related_account_id:
            raise ValidationError(
                'A transfer must name the other account.')
        if (self.related_account_id
                and self.related_account_id == self.account_id):
            raise ValidationError(
                'A transfer cannot go to the same account.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Loan(models.Model):
    """A loan taken by a customer."""
    LOAN_TYPE_CHOICES = [
        ('personal', 'Personal Loan'),
        ('home', 'Home Loan'),
        ('business', 'Business Loan'),
        ('education', 'Education Loan'),
        ('agriculture', 'Agriculture Loan'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('active', 'Active'),
        ('closed', 'Closed'),
        ('rejected', 'Rejected'),
    ]
    ACTIVE_STATUSES = ['approved', 'active']
    customer = models.ForeignKey(
        Customer, on_delete=models.PROTECT,
        related_name='loans')
    account = models.ForeignKey(
        Account, on_delete=models.SET_NULL,
        related_name='loans', null=True, blank=True,
        help_text='Account the loan is disbursed to, if any')
    loan_type = models.CharField(
        max_length=20, choices=LOAN_TYPE_CHOICES,
        default='personal')
    amount = models.DecimalField(
        max_digits=12, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text='Loan amount in BDT — must be greater than zero')
    interest_rate = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal('9.50'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Annual interest rate in percent')
    duration_months = models.PositiveIntegerField(
        default=12,
        validators=[MinValueValidator(1)],
        help_text='Repayment period in months')
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES,
        default='pending')
    disbursed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return (f'{self.get_loan_type_display()} — '
                f'৳{self.amount:,.0f} ({self.customer.name})')

    def get_absolute_url(self):
        return reverse('loan_detail', args=[self.pk])

    @property
    def total_interest(self):
        """Simple interest over the loan period."""
        return (self.amount * self.interest_rate / Decimal('100')
                * Decimal(self.duration_months) / Decimal('12'))

    @property
    def total_payable(self):
        return self.amount + self.total_interest

    @property
    def monthly_installment(self):
        if not self.duration_months:
            return Decimal('0.00')
        return self.total_payable / Decimal(self.duration_months)

    @property
    def is_active(self):
        return self.status in self.ACTIVE_STATUSES

    def clean(self):
        if self.amount is not None and self.amount <= 0:
            raise ValidationError(
                'A loan amount must be greater than zero.')
        if (self.interest_rate is not None
                and self.interest_rate < 0):
            raise ValidationError(
                'The interest rate cannot be negative.')
        if (self.duration_months is not None
                and self.duration_months < 1):
            raise ValidationError(
                'The loan duration must be at least 1 month.')
        if self.account_id and self.account.customer_id \
                != self.customer_id:
            raise ValidationError(
                'The disbursement account must belong to the '
                'same customer as the loan.')

    def save(self, *args, **kwargs):
        if self.status == 'active' and not self.disbursed_at:
            self.disbursed_at = timezone.now()
        self.full_clean()
        super().save(*args, **kwargs)
