"""Models for the Expense Tracker."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Sum
from django.urls import reverse
from django.utils import timezone


class Category(models.Model):
    """A money category, e.g. Food, Transport, Salary."""
    TYPE_CHOICES = [
        ('income', 'Income'),
        ('expense', 'Expense'),
    ]
    name = models.CharField(max_length=100)
    type = models.CharField(max_length=10, choices=TYPE_CHOICES,
                            default='expense')
    colour = models.CharField(
        max_length=7, blank=True,
        help_text='Hex colour, e.g. #e74c3c (optional)')

    class Meta:
        ordering = ['type', 'name']
        verbose_name_plural = 'categories'
        constraints = [
            models.UniqueConstraint(
                fields=['name', 'type'], name='unique_category_per_type')
        ]

    def __str__(self):
        return f'{self.name} ({self.get_type_display()})'

    def get_absolute_url(self):
        return reverse('category_list')

    def total_for_month(self, year, month):
        """Net total of this category's transactions in a given month."""
        total = self.transactions.filter(
            date__year=year, date__month=month).aggregate(
            total=Sum('amount'))['total']
        return total or Decimal('0')


class Transaction(models.Model):
    """One income or expense entry."""
    TYPE_CHOICES = [
        ('income', 'Income'),
        ('expense', 'Expense'),
    ]
    PAYMENT_CHOICES = [
        ('cash', 'Cash'),
        ('card', 'Card'),
        ('bank', 'Bank Transfer'),
        ('mobile', 'Mobile Banking'),
    ]
    title = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    type = models.CharField(max_length=10, choices=TYPE_CHOICES,
                            default='expense')
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='transactions')
    date = models.DateField(default=timezone.localdate)
    payment_method = models.CharField(
        max_length=10, choices=PAYMENT_CHOICES, default='cash')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']

    def __str__(self):
        sign = '+' if self.type == 'income' else '-'
        return f'{sign}৳{self.amount} — {self.title}'

    def get_absolute_url(self):
        return reverse('transaction_detail', args=[self.pk])

    def clean(self):
        if self.amount is not None and self.amount <= 0:
            raise ValidationError(
                {'amount': 'Amount must be greater than zero.'})
        if self.category is not None and self.category.type != self.type:
            raise ValidationError(
                {'category': (
                    f'Category "{self.category.name}" is an '
                    f'{self.category.get_type_display().lower()} category, '
                    f'but this is a {self.get_type_display().lower()} '
                    'transaction.')})

    @property
    def signed_amount(self):
        """Positive for income, negative for expense."""
        return self.amount if self.type == 'income' else -self.amount


class Budget(models.Model):
    """A monthly spending limit for one expense category."""
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name='budgets')
    month = models.DateField(
        help_text='Any day in the month the budget applies to')
    limit = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        ordering = ['-month', 'category__name']
        constraints = [
            models.UniqueConstraint(
                fields=['category', 'month'],
                name='unique_budget_per_category_month')
        ]

    def __str__(self):
        return (f'{self.category.name} — ৳{self.limit} '
                f'({self.month.strftime("%B %Y")})')

    def get_absolute_url(self):
        return reverse('budget_list')

    def clean(self):
        if self.limit is not None and self.limit <= 0:
            raise ValidationError(
                {'limit': 'Budget limit must be greater than zero.'})
        if self.category_id and self.category.type != 'expense':
            raise ValidationError(
                {'category': 'Budgets can only be set for expense '
                             'categories.'})

    def save(self, *args, **kwargs):
        # Normalise the month to the 1st so the unique constraint
        # treats any day in the same month as the same budget.
        if self.month:
            self.month = self.month.replace(day=1)
        super().save(*args, **kwargs)

    @property
    def spent(self):
        """Total spent in this category during the budget month."""
        total = Transaction.objects.filter(
            type='expense', category=self.category,
            date__year=self.month.year,
            date__month=self.month.month).aggregate(
            total=Sum('amount'))['total']
        return total or Decimal('0')

    @property
    def remaining(self):
        return self.limit - self.spent

    @property
    def is_over_budget(self):
        return self.spent > self.limit

    @property
    def percent_used(self):
        if self.limit == 0:
            return Decimal('0')
        return (self.spent / self.limit * 100).quantize(Decimal('0.1'))
