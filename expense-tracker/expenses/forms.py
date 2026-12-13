"""Forms for the Expense Tracker."""
from django import forms

from .models import Budget, Category, Transaction


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'type', 'colour']
        widgets = {
            'colour': forms.TextInput(attrs={'type': 'color'}),
        }


class TransactionForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ['title', 'amount', 'type', 'category', 'date',
                  'payment_method', 'notes']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Show categories grouped by type; the model's clean() still
        # rejects a category whose type does not match the transaction.
        self.fields['category'].queryset = Category.objects.all()


class BudgetForm(forms.ModelForm):
    class Meta:
        model = Budget
        fields = ['category', 'month', 'limit']
        widgets = {
            'month': forms.DateInput(attrs={'type': 'date'}),
        }
        help_texts = {
            'month': 'Pick any day in the month; the budget applies to '
                     'that whole month.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = Category.objects.filter(
            type='expense')
