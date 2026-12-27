"""Forms for the Customer Relationship Management System."""
from django import forms

from .models import Contact, Customer, Deal, Interaction


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ['name', 'company', 'email', 'phone', 'address',
                  'status', 'source']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
        }


class ContactForm(forms.ModelForm):
    class Meta:
        model = Contact
        fields = ['customer', 'name', 'role', 'email', 'phone']

    def __init__(self, *args, customer=None, **kwargs):
        super().__init__(*args, **kwargs)
        if customer is not None:
            self.fields['customer'].initial = customer
            self.fields['customer'].queryset = Customer.objects.filter(
                pk=customer.pk)


class DealForm(forms.ModelForm):
    class Meta:
        model = Deal
        fields = ['customer', 'title', 'value', 'stage',
                  'probability', 'expected_close_date']
        widgets = {
            'expected_close_date': forms.DateInput(
                attrs={'type': 'date'}),
        }

    def __init__(self, *args, customer=None, **kwargs):
        super().__init__(*args, **kwargs)
        if customer is not None:
            self.fields['customer'].initial = customer
            self.fields['customer'].queryset = Customer.objects.filter(
                pk=customer.pk)


class InteractionForm(forms.ModelForm):
    class Meta:
        model = Interaction
        fields = ['customer', 'deal', 'interaction_type', 'subject',
                  'notes', 'interaction_date', 'follow_up_date']
        widgets = {
            'interaction_date': forms.DateTimeInput(
                attrs={'type': 'datetime-local'}),
            'follow_up_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, customer=None, **kwargs):
        super().__init__(*args, **kwargs)
        if customer is not None:
            self.fields['customer'].initial = customer
            self.fields['customer'].queryset = Customer.objects.filter(
                pk=customer.pk)
            self.fields['deal'].queryset = Deal.objects.filter(
                customer=customer)
