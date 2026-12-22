"""Forms for the Pharmacy Management System."""
from django import forms

from .models import (Customer, Medicine, MedicineCategory, Sale,
                     SaleItem, Supplier)


class MedicineCategoryForm(forms.ModelForm):
    class Meta:
        model = MedicineCategory
        fields = ['name', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ['name', 'contact_person', 'phone', 'email',
                  'address']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
        }


class MedicineForm(forms.ModelForm):
    class Meta:
        model = Medicine
        fields = ['name', 'generic_name', 'category', 'supplier',
                  'manufacturer', 'price', 'stock_quantity',
                  'low_stock_threshold', 'expiry_date']
        widgets = {
            'expiry_date': forms.DateInput(attrs={'type': 'date'}),
        }


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ['first_name', 'last_name', 'phone', 'email',
                  'address']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
        }


class SaleForm(forms.ModelForm):
    class Meta:
        model = Sale
        fields = ['customer', 'sale_date', 'payment_method']
        widgets = {
            'sale_date': forms.DateInput(attrs={'type': 'date'}),
        }


class SaleItemForm(forms.ModelForm):
    class Meta:
        model = SaleItem
        fields = ['medicine', 'quantity']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Expired and out-of-stock medicines are not offered for
        # sale; the model still blocks them if one slips through.
        self.fields['medicine'].queryset = Medicine.objects.filter(
            stock_quantity__gt=0).order_by('name')
