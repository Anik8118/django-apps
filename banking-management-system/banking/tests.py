"""Tests for the Banking Management System."""
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import Client, TestCase
from django.urls import reverse

from .models import Account, Branch, Customer, Loan, Transaction


def make_branch(name='Dhanmondi', code='DHK-001'):
    branch, _ = Branch.objects.get_or_create(
        code=code,
        defaults={'name': name, 'address': 'Dhanmondi, Dhaka',
                  'phone': '01711111111',
                  'manager_name': 'Karim Uddin'})
    return branch


def make_customer(name='Anik Hasan', phone='01822222222',
                  nid=None):
    customer, _ = Customer.objects.get_or_create(
        phone=phone,
        defaults={'name': name, 'email': 'anik@example.com',
                  'address': 'Mirpur, Dhaka', 'nid': nid})
    return customer


def make_account(customer=None, branch=None, account_type='savings',
                 balance='0.00'):
    if customer is None:
        customer = make_customer()
    if branch is None:
        branch = make_branch()
    account = Account.objects.create(
        customer=customer, branch=branch,
        account_type=account_type)
    if Decimal(balance) > 0:
        account.deposit(Decimal(balance), 'Opening deposit')
    return account


def make_loan(customer=None, amount='100000.00', loan_type='personal',
              interest_rate='9.50', duration_months=12):
    if customer is None:
        customer = make_customer()
    return Loan.objects.create(
        customer=customer, loan_type=loan_type,
        amount=Decimal(amount), interest_rate=Decimal(interest_rate),
        duration_months=duration_months)


class BranchModelTests(TestCase):
    def test_create_and_str(self):
        branch = make_branch()
        self.assertEqual(str(branch), 'Dhanmondi (DHK-001)')
        self.assertTrue(branch.is_active)

    def test_branch_code_must_be_unique(self):
        make_branch()
        with self.assertRaises(ValidationError):
            Branch.objects.create(
                name='Mirpur', code='DHK-001',
                address='Mirpur, Dhaka', phone='01722222222')

    def test_account_count_and_total_deposits(self):
        branch = make_branch()
        customer = make_customer()
        make_account(customer, branch, balance='5000.00')
        make_account(customer, branch, account_type='current',
                     balance='3000.00')
        self.assertEqual(branch.account_count, 2)
        self.assertEqual(branch.total_deposits, Decimal('8000.00'))

    def test_branch_with_accounts_cannot_be_deleted(self):
        branch = make_branch()
        make_account(branch=branch)
        with self.assertRaises(Exception):
            branch.delete()


class CustomerModelTests(TestCase):
    def test_create_and_str(self):
        customer = make_customer()
        self.assertEqual(str(customer), 'Anik Hasan (01822222222)')

    def test_nid_must_be_unique_when_given(self):
        make_customer(nid='1234567890')
        with self.assertRaises(ValidationError):
            make_customer(name='Rahim', phone='01933333333',
                          nid='1234567890')

    def test_total_balance_sums_accounts(self):
        customer = make_customer()
        make_account(customer, balance='2000.00')
        make_account(customer, balance='1500.00')
        self.assertEqual(customer.total_balance, Decimal('3500.00'))
        self.assertEqual(customer.account_count, 2)


class AccountModelTests(TestCase):
    def test_account_number_auto_generated_and_unique(self):
        first = make_account()
        second = make_account()
        self.assertEqual(len(first.account_number), 10)
        self.assertTrue(first.account_number.startswith('1'))
        self.assertNotEqual(first.account_number,
                            second.account_number)

    def test_account_number_must_be_unique(self):
        account = make_account()
        duplicate = Account(
            account_number=account.account_number,
            customer=make_customer(name='B', phone='01999999999'),
            branch=make_branch(name='X', code='X-1'),
            account_type='savings')
        with self.assertRaises(ValidationError):
            duplicate.save()

    def test_balance_cannot_be_negative(self):
        account = make_account()
        account.balance = Decimal('-100.00')
        with self.assertRaises(ValidationError):
            account.save()

    def test_str_shows_number_customer_and_type(self):
        account = make_account()
        self.assertIn('Anik Hasan', str(account))
        self.assertIn('Savings', str(account))

    def test_account_types(self):
        for value, label in Account.ACCOUNT_TYPE_CHOICES:
            account = make_account(account_type=value)
            self.assertEqual(account.get_account_type_display(), label)


class DepositTests(TestCase):
    def test_deposit_increases_balance_and_records_transaction(self):
        account = make_account(balance='1000.00')
        account.deposit(Decimal('500.00'), 'Salary')
        account.refresh_from_db()
        self.assertEqual(account.balance, Decimal('1500.00'))
        txn = account.transactions.get(
            transaction_type='deposit', amount=Decimal('500.00'))
        self.assertEqual(txn.transaction_type, 'deposit')
        self.assertEqual(txn.amount, Decimal('500.00'))
        self.assertEqual(txn.balance_after, Decimal('1500.00'))

    def test_deposit_zero_or_negative_blocked(self):
        account = make_account()
        for bad in (Decimal('0.00'), Decimal('-100.00')):
            with self.assertRaises(ValidationError):
                account.deposit(bad)
        account.refresh_from_db()
        self.assertEqual(account.balance, Decimal('0.00'))
        self.assertEqual(account.transactions.count(), 0)

    def test_deposit_to_inactive_account_blocked(self):
        account = make_account()
        account.is_active = False
        account.save()
        with self.assertRaises(ValidationError):
            account.deposit(Decimal('100.00'))


class WithdrawTests(TestCase):
    def test_withdraw_decreases_balance_and_records_transaction(self):
        account = make_account(balance='2000.00')
        account.withdraw(Decimal('750.00'), 'ATM')
        account.refresh_from_db()
        self.assertEqual(account.balance, Decimal('1250.00'))
        txn = account.transactions.get(
            transaction_type='withdrawal')
        self.assertEqual(txn.balance_after, Decimal('1250.00'))

    def test_withdraw_full_balance_allowed(self):
        account = make_account(balance='1000.00')
        account.withdraw(Decimal('1000.00'))
        account.refresh_from_db()
        self.assertEqual(account.balance, Decimal('0.00'))

    def test_withdraw_more_than_balance_blocked(self):
        account = make_account(balance='500.00')
        with self.assertRaises(ValidationError):
            account.withdraw(Decimal('500.01'))
        account.refresh_from_db()
        self.assertEqual(account.balance, Decimal('500.00'))
        self.assertEqual(account.transactions.count(), 1)

    def test_withdraw_zero_or_negative_blocked(self):
        account = make_account(balance='500.00')
        for bad in (Decimal('0.00'), Decimal('-50.00')):
            with self.assertRaises(ValidationError):
                account.withdraw(bad)


class TransferTests(TestCase):
    def setUp(self):
        self.branch = make_branch()
        self.source = make_account(
            make_customer(name='Sender', phone='01811111111'),
            self.branch, balance='5000.00')
        self.destination = make_account(
            make_customer(name='Receiver', phone='01822222222'),
            self.branch, balance='1000.00')

    def test_transfer_moves_money_and_creates_two_records(self):
        self.source.transfer_to(self.destination, Decimal('2000.00'))
        self.source.refresh_from_db()
        self.destination.refresh_from_db()
        self.assertEqual(self.source.balance, Decimal('3000.00'))
        self.assertEqual(self.destination.balance, Decimal('3000.00'))
        out = self.source.transactions.get(
            transaction_type='transfer_out')
        in_txn = self.destination.transactions.get(
            transaction_type='transfer_in')
        self.assertEqual(out.amount, Decimal('2000.00'))
        self.assertEqual(out.balance_after, Decimal('3000.00'))
        self.assertEqual(out.related_account, self.destination)
        self.assertEqual(in_txn.balance_after, Decimal('3000.00'))
        self.assertEqual(in_txn.related_account, self.source)

    def test_transfer_more_than_balance_blocked(self):
        with self.assertRaises(ValidationError):
            self.source.transfer_to(self.destination,
                                    Decimal('5000.01'))
        self.source.refresh_from_db()
        self.destination.refresh_from_db()
        self.assertEqual(self.source.balance, Decimal('5000.00'))
        self.assertEqual(self.destination.balance, Decimal('1000.00'))
        self.assertEqual(Transaction.objects.count(), 2)

    def test_transfer_to_same_account_blocked(self):
        with self.assertRaises(ValidationError):
            self.source.transfer_to(self.source, Decimal('100.00'))

    def test_transfer_zero_or_negative_blocked(self):
        for bad in (Decimal('0.00'), Decimal('-100.00')):
            with self.assertRaises(ValidationError):
                self.source.transfer_to(self.destination, bad)

    def test_transfer_to_inactive_account_blocked(self):
        self.destination.is_active = False
        self.destination.save()
        with self.assertRaises(ValidationError):
            self.source.transfer_to(self.destination,
                                    Decimal('100.00'))


class TransactionModelTests(TestCase):
    def test_direct_transaction_amount_must_be_positive(self):
        account = make_account()
        with self.assertRaises(ValidationError):
            Transaction.objects.create(
                account=account, transaction_type='deposit',
                amount=Decimal('0.00'), balance_after=Decimal('0.00'))

    def test_transfer_transaction_needs_related_account(self):
        account = make_account()
        with self.assertRaises(ValidationError):
            Transaction.objects.create(
                account=account, transaction_type='transfer_out',
                amount=Decimal('100.00'),
                balance_after=Decimal('0.00'))

    def test_transaction_str(self):
        account = make_account(balance='1000.00')
        txn = account.transactions.get()
        self.assertIn('Deposit', str(txn))
        self.assertIn('1,000', str(txn))

    def test_is_credit(self):
        account = make_account(balance='1000.00')
        deposit = account.transactions.get()
        self.assertTrue(deposit.is_credit)
        account.withdraw(Decimal('100.00'))
        withdrawal = account.transactions.get(
            transaction_type='withdrawal')
        self.assertFalse(withdrawal.is_credit)


class LoanModelTests(TestCase):
    def test_create_and_str(self):
        loan = make_loan()
        self.assertIn('Personal Loan', str(loan))
        self.assertIn('100,000', str(loan))
        self.assertEqual(loan.status, 'pending')

    def test_loan_amount_must_be_positive(self):
        customer = make_customer()
        with self.assertRaises(ValidationError):
            Loan.objects.create(
                customer=customer, loan_type='personal',
                amount=Decimal('0.00'), interest_rate=Decimal('9.50'),
                duration_months=12)

    def test_negative_interest_rate_blocked(self):
        customer = make_customer()
        with self.assertRaises(ValidationError):
            Loan.objects.create(
                customer=customer, loan_type='personal',
                amount=Decimal('50000.00'),
                interest_rate=Decimal('-1.00'), duration_months=12)

    def test_monthly_installment_simple_interest(self):
        loan = make_loan(amount='120000.00', interest_rate='10.00',
                         duration_months=12)
        # Interest = 120000 * 10% * 1 year = 12000; total 132000 / 12
        self.assertEqual(loan.monthly_installment, Decimal('11000.00'))
        self.assertEqual(loan.total_payable, Decimal('132000.00'))

    def test_disbursement_account_must_belong_to_customer(self):
        customer = make_customer()
        other = make_customer(name='Other', phone='01988888888')
        other_account = make_account(other)
        loan = Loan(customer=customer, account=other_account,
                    loan_type='personal', amount=Decimal('1000.00'),
                    interest_rate=Decimal('9.50'), duration_months=6)
        with self.assertRaises(ValidationError):
            loan.save()

    def test_loan_becomes_active_sets_disbursed_at(self):
        loan = make_loan()
        self.assertIsNone(loan.disbursed_at)
        loan.status = 'active'
        loan.save()
        self.assertIsNotNone(loan.disbursed_at)


class ViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.branch = make_branch()
        self.customer = make_customer()
        self.account = make_account(self.customer, self.branch,
                                    balance='5000.00')
        self.loan = make_loan(self.customer)

    def test_dashboard_returns_200(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Dashboard')
        self.assertContains(response, '5,000')

    def test_list_pages_return_200(self):
        for name in ('branch_list', 'customer_list', 'account_list',
                     'transaction_list', 'loan_list'):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200, name)

    def test_detail_pages_return_200(self):
        for name, pk in (
                ('branch_detail', self.branch.pk),
                ('customer_detail', self.customer.pk),
                ('account_detail', self.account.pk),
                ('loan_detail', self.loan.pk)):
            response = self.client.get(reverse(name, args=[pk]))
            self.assertEqual(response.status_code, 200, name)

    def test_transaction_detail_returns_200(self):
        txn = self.account.transactions.get()
        response = self.client.get(
            reverse('transaction_detail', args=[txn.pk]))
        self.assertEqual(response.status_code, 200)

    def test_search_filters_accounts(self):
        response = self.client.get(
            reverse('account_list'),
            {'q': self.account.account_number})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.account.account_number)
        response = self.client.get(
            reverse('account_list'), {'q': 'zzz-no-match'})
        self.assertNotContains(response, self.account.account_number)

    def test_account_type_filter(self):
        make_account(account_type='current')
        response = self.client.get(
            reverse('account_list'), {'type': 'current'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['accounts']), 1)

    def test_create_branch_via_post(self):
        response = self.client.post(reverse('branch_create'), {
            'name': 'Mirpur', 'code': 'MIR-002',
            'address': 'Mirpur, Dhaka', 'phone': '01722222222',
            'manager_name': 'Salma Begum', 'is_active': 'on'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Branch.objects.filter(code='MIR-002').exists())

    def test_create_customer_via_post(self):
        response = self.client.post(reverse('customer_create'), {
            'name': 'Rahim Uddin', 'phone': '01944444444',
            'email': '', 'address': 'Uttara, Dhaka', 'nid': '',
            'date_of_birth': ''})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Customer.objects.filter(
            name='Rahim Uddin').exists())

    def test_create_account_via_post_generates_number(self):
        response = self.client.post(reverse('account_create'), {
            'customer': self.customer.pk, 'branch': self.branch.pk,
            'account_type': 'current', 'is_active': 'on'})
        self.assertEqual(response.status_code, 302)
        account = Account.objects.filter(
            customer=self.customer, account_type='current').first()
        self.assertIsNotNone(account)
        self.assertTrue(account.account_number)

    def test_deposit_via_post_updates_balance(self):
        response = self.client.post(reverse('deposit_create'), {
            'account': self.account.pk, 'amount': '2500.00',
            'description': 'Test deposit'})
        self.assertEqual(response.status_code, 302)
        self.account.refresh_from_db()
        self.assertEqual(self.account.balance, Decimal('7500.00'))

    def test_withdraw_over_balance_via_post_is_rejected(self):
        response = self.client.post(reverse('withdraw_create'), {
            'account': self.account.pk, 'amount': '999999.00',
            'description': 'Too much'})
        self.assertEqual(response.status_code, 200)
        self.account.refresh_from_db()
        self.assertEqual(self.account.balance, Decimal('5000.00'))

    def test_transfer_via_post_moves_money(self):
        other = make_account(
            make_customer(name='Tina', phone='01955555555'),
            self.branch)
        response = self.client.post(reverse('transfer_create'), {
            'from_account': self.account.pk,
            'to_account': other.pk, 'amount': '1000.00',
            'description': 'Test transfer'})
        self.assertEqual(response.status_code, 302)
        self.account.refresh_from_db()
        other.refresh_from_db()
        self.assertEqual(self.account.balance, Decimal('4000.00'))
        self.assertEqual(other.balance, Decimal('1000.00'))

    def test_transfer_same_account_via_post_is_rejected(self):
        response = self.client.post(reverse('transfer_create'), {
            'from_account': self.account.pk,
            'to_account': self.account.pk, 'amount': '100.00',
            'description': ''})
        self.assertEqual(response.status_code, 200)
        self.account.refresh_from_db()
        self.assertEqual(self.account.balance, Decimal('5000.00'))

    def test_loan_status_flow_via_mark(self):
        response = self.client.get(
            reverse('loan_mark', args=[self.loan.pk, 'approved']))
        self.assertEqual(response.status_code, 302)
        self.loan.refresh_from_db()
        self.assertEqual(self.loan.status, 'approved')
        response = self.client.get(
            reverse('loan_mark', args=[self.loan.pk, 'active']))
        self.loan.refresh_from_db()
        self.assertEqual(self.loan.status, 'active')
        self.assertIsNotNone(self.loan.disbursed_at)

    def test_loan_invalid_status_move_rejected(self):
        response = self.client.get(
            reverse('loan_mark', args=[self.loan.pk, 'closed']))
        self.assertEqual(response.status_code, 302)
        self.loan.refresh_from_db()
        self.assertEqual(self.loan.status, 'pending')

    def test_create_loan_via_post(self):
        response = self.client.post(reverse('loan_create'), {
            'customer': self.customer.pk, 'account': '',
            'loan_type': 'home', 'amount': '500000.00',
            'interest_rate': '8.50', 'duration_months': '60',
            'status': 'pending'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Loan.objects.filter(
            loan_type='home', amount=Decimal('500000.00')).exists())


class AdminTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            'admin', 'admin@example.com', 'password123')
        self.client = Client()
        self.client.force_login(self.admin)

    def test_admin_pages_return_200(self):
        for path in ('/admin/', '/admin/banking/branch/',
                     '/admin/banking/customer/',
                     '/admin/banking/account/',
                     '/admin/banking/transaction/',
                     '/admin/banking/loan/'):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200, path)

    def test_admin_can_add_branch(self):
        response = self.client.post('/admin/banking/branch/add/', {
            'name': 'Chattogram', 'code': 'CTG-001',
            'address': 'Agrabad, Chattogram', 'phone': '01733333333',
            'manager_name': '', 'is_active': 'on',
            'accounts-TOTAL_FORMS': '0',
            'accounts-INITIAL_FORMS': '0',
            'accounts-MIN_NUM_FORMS': '0',
            'accounts-MAX_NUM_FORMS': '1000'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Branch.objects.filter(code='CTG-001').exists())
