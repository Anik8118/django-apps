"""Forms for the Banking Management System."""
from django import forms

from .models import Account, Branch, Customer, Loan, Transaction


class BranchForm(forms.ModelForm):
    class Meta:
        model = Branch
        fields = ['name', 'code', 'address', 'phone',
                  'manager_name', 'is_active']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
        }


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ['name', 'phone', 'email', 'address', 'nid',
                  'date_of_birth']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
            'date_of_birth': forms.DateInput(
                attrs={'type': 'date'}),
        }


class AccountForm(forms.ModelForm):
    class Meta:
        model = Account
        fields = ['customer', 'branch', 'account_type', 'is_active']
        help_texts = {
            'account_type': 'Savings, Current or Fixed Deposit',
        }

    def __init__(self, *args, customer=None, branch=None, **kwargs):
        super().__init__(*args, **kwargs)
        if customer is not None:
            self.fields['customer'].initial = customer
            self.fields['customer'].queryset = (
                Customer.objects.filter(pk=customer.pk))
        if branch is not None:
            self.fields['branch'].initial = branch
            self.fields['branch'].queryset = (
                Branch.objects.filter(pk=branch.pk))


class DepositForm(forms.Form):
    account = forms.ModelChoiceField(
        queryset=Account.objects.filter(is_active=True),
        help_text='Only active accounts can receive a deposit')
    amount = forms.DecimalField(
        min_value=0.01, decimal_places=2,
        help_text='Amount in BDT — must be greater than zero')
    description = forms.CharField(
        max_length=255, required=False,
        help_text='e.g. Salary, cash deposit')

    def __init__(self, *args, account=None, **kwargs):
        super().__init__(*args, **kwargs)
        if account is not None:
            self.fields['account'].initial = account
            self.fields['account'].queryset = (
                Account.objects.filter(pk=account.pk))


class WithdrawForm(forms.Form):
    account = forms.ModelChoiceField(
        queryset=Account.objects.filter(is_active=True),
        help_text='Only active accounts can be withdrawn from')
    amount = forms.DecimalField(
        min_value=0.01, decimal_places=2,
        help_text='Amount in BDT — cannot exceed the balance')
    description = forms.CharField(
        max_length=255, required=False,
        help_text='e.g. ATM withdrawal, cash withdrawal')

    def __init__(self, *args, account=None, **kwargs):
        super().__init__(*args, **kwargs)
        if account is not None:
            self.fields['account'].initial = account
            self.fields['account'].queryset = (
                Account.objects.filter(pk=account.pk))


class TransferForm(forms.Form):
    from_account = forms.ModelChoiceField(
        queryset=Account.objects.filter(is_active=True),
        label='From account',
        help_text='The account the money leaves')
    to_account = forms.ModelChoiceField(
        queryset=Account.objects.filter(is_active=True),
        label='To account',
        help_text='The account the money goes to')
    amount = forms.DecimalField(
        min_value=0.01, decimal_places=2,
        help_text='Amount in BDT — cannot exceed the balance '
                  'of the source account')
    description = forms.CharField(
        max_length=255, required=False)

    def __init__(self, *args, account=None, **kwargs):
        super().__init__(*args, **kwargs)
        if account is not None:
            self.fields['from_account'].initial = account
            self.fields['from_account'].queryset = (
                Account.objects.filter(pk=account.pk))

    def clean(self):
        cleaned = super().clean()
        source = cleaned.get('from_account')
        destination = cleaned.get('to_account')
        if source and destination and source.pk == destination.pk:
            raise forms.ValidationError(
                'The source and destination accounts must be '
                'different.')
        return cleaned


class LoanForm(forms.ModelForm):
    class Meta:
        model = Loan
        fields = ['customer', 'account', 'loan_type', 'amount',
                  'interest_rate', 'duration_months', 'status']
        help_texts = {
            'interest_rate': 'Annual interest rate in percent',
            'duration_months': 'Repayment period in months',
        }

    def __init__(self, *args, customer=None, **kwargs):
        super().__init__(*args, **kwargs)
        if customer is not None:
            self.fields['customer'].initial = customer
            self.fields['customer'].queryset = (
                Customer.objects.filter(pk=customer.pk))
            self.fields['account'].queryset = (
                Account.objects.filter(customer=customer))
