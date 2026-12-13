"""Tests for the Expense Tracker."""
from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .models import Budget, Category, Transaction


class ExpenseModelTests(TestCase):
    def setUp(self):
        self.food = Category.objects.create(
            name='Food', type='expense', colour='#e74c3c')
        self.salary = Category.objects.create(
            name='Salary', type='income', colour='#27ae60')
        self.tx_salary = Transaction.objects.create(
            title='December salary', amount=Decimal('50000'),
            type='income', category=self.salary,
            date=date(2026, 12, 1), payment_method='bank')
        self.tx_food = Transaction.objects.create(
            title='Lunch at canteen', amount=Decimal('250'),
            type='expense', category=self.food,
            date=date(2026, 12, 5), payment_method='cash',
            notes='rice and chicken')
        self.tx_transport = Transaction.objects.create(
            title='Bus fare', amount=Decimal('120'),
            type='expense', category=self.food,
            date=date(2026, 12, 6), payment_method='cash')

    def test_category_str(self):
        self.assertEqual(str(self.food), 'Food (Expense)')
        self.assertEqual(str(self.salary), 'Salary (Income)')

    def test_transaction_str_and_signed_amount(self):
        self.assertIn('December salary', str(self.tx_salary))
        self.assertEqual(self.tx_salary.signed_amount, Decimal('50000'))
        self.assertEqual(self.tx_food.signed_amount, Decimal('-250'))

    def test_negative_amount_rejected(self):
        tx = Transaction(title='Bad', amount=Decimal('-10'),
                         type='expense', date=date(2026, 12, 1))
        with self.assertRaises(ValidationError):
            tx.full_clean()

    def test_category_type_must_match_transaction_type(self):
        tx = Transaction(title='Mismatch', amount=Decimal('100'),
                         type='income', category=self.food,
                         date=date(2026, 12, 1))
        with self.assertRaises(ValidationError):
            tx.full_clean()

    def test_category_monthly_total(self):
        self.assertEqual(self.food.total_for_month(2026, 12),
                         Decimal('370'))
        self.assertEqual(self.salary.total_for_month(2026, 12),
                         Decimal('50000'))
        self.assertEqual(self.food.total_for_month(2026, 11),
                         Decimal('0'))

    def test_budget_spent_remaining_and_percent(self):
        budget = Budget.objects.create(
            category=self.food, month=date(2026, 12, 15),
            limit=Decimal('1000'))
        # Month is normalised to the 1st.
        self.assertEqual(budget.month, date(2026, 12, 1))
        self.assertEqual(budget.spent, Decimal('370'))
        self.assertEqual(budget.remaining, Decimal('630'))
        self.assertEqual(budget.percent_used, Decimal('37.0'))
        self.assertFalse(budget.is_over_budget)

    def test_budget_over_limit_flag(self):
        budget = Budget.objects.create(
            category=self.food, month=date(2026, 12, 1),
            limit=Decimal('300'))
        self.assertTrue(budget.is_over_budget)
        self.assertEqual(budget.remaining, Decimal('-70'))

    def test_budget_rejects_income_category(self):
        budget = Budget(category=self.salary, month=date(2026, 12, 1),
                        limit=Decimal('1000'))
        with self.assertRaises(ValidationError):
            budget.full_clean()


class ExpenseViewTests(TestCase):
    def setUp(self):
        self.food = Category.objects.create(name='Food', type='expense')
        self.salary = Category.objects.create(name='Salary', type='income')
        Transaction.objects.create(
            title='December salary', amount=Decimal('50000'),
            type='income', category=self.salary, date=date(2026, 12, 1),
            payment_method='bank')
        Transaction.objects.create(
            title='Lunch at canteen', amount=Decimal('250'),
            type='expense', category=self.food, date=date(2026, 12, 5),
            payment_method='cash', notes='rice and chicken')
        Transaction.objects.create(
            title='Old grocery run', amount=Decimal('800'),
            type='expense', category=self.food, date=date(2026, 11, 20),
            payment_method='card')

    def test_dashboard_totals(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_income'], Decimal('50000'))
        self.assertEqual(response.context['total_expense'], Decimal('1050'))
        self.assertEqual(response.context['balance'], Decimal('48950'))

    def test_transaction_list_search(self):
        response = self.client.get(reverse('transaction_list'),
                                   {'q': 'canteen'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['transactions']), 1)
        response = self.client.get(reverse('transaction_list'),
                                   {'q': 'rice'})
        self.assertEqual(len(response.context['transactions']), 1)

    def test_transaction_list_filter_by_category_and_type(self):
        response = self.client.get(
            reverse('transaction_list'),
            {'category': self.food.pk, 'type': 'expense'})
        self.assertEqual(len(response.context['transactions']), 2)
        response = self.client.get(reverse('transaction_list'),
                                   {'type': 'income'})
        self.assertEqual(len(response.context['transactions']), 1)

    def test_transaction_list_filter_by_month(self):
        response = self.client.get(reverse('transaction_list'),
                                   {'month': '2026-11'})
        self.assertEqual(len(response.context['transactions']), 1)
        self.assertEqual(response.context['total_expense'], Decimal('800'))

    def test_monthly_summary_totals(self):
        response = self.client.get(reverse('monthly_summary'),
                                   {'year': 2026, 'month': 12})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_income'], Decimal('50000'))
        self.assertEqual(response.context['total_expense'], Decimal('250'))
        self.assertEqual(response.context['balance'], Decimal('49750'))
        self.assertEqual(len(response.context['expense_by_category']), 1)

    def test_transaction_crud(self):
        create = self.client.post(reverse('transaction_create'), {
            'title': 'Rickshaw fare', 'amount': '60', 'type': 'expense',
            'category': self.food.pk, 'date': '2026-12-12',
            'payment_method': 'cash', 'notes': ''})
        self.assertEqual(create.status_code, 302)
        tx = Transaction.objects.get(title='Rickshaw fare')
        update = self.client.post(
            reverse('transaction_update', args=[tx.pk]), {
                'title': 'Rickshaw fare', 'amount': '80', 'type': 'expense',
                'category': self.food.pk, 'date': '2026-12-12',
                'payment_method': 'cash', 'notes': ''})
        self.assertEqual(update.status_code, 302)
        tx.refresh_from_db()
        self.assertEqual(tx.amount, Decimal('80'))
        delete = self.client.post(
            reverse('transaction_delete', args=[tx.pk]))
        self.assertEqual(delete.status_code, 302)
        self.assertFalse(Transaction.objects.filter(pk=tx.pk).exists())

    def test_category_crud_and_budget_pages(self):
        create = self.client.post(reverse('category_create'), {
            'name': 'Transport', 'type': 'expense', 'colour': '#3498db'})
        self.assertEqual(create.status_code, 302)
        self.assertTrue(Category.objects.filter(name='Transport').exists())
        budget = self.client.post(reverse('budget_create'), {
            'category': self.food.pk, 'month': '2026-12-10',
            'limit': '5000'})
        self.assertEqual(budget.status_code, 302)
        self.assertEqual(Budget.objects.count(), 1)
        for name in ('category_list', 'budget_list', 'monthly_summary'):
            self.assertEqual(
                self.client.get(reverse(name)).status_code, 200)
