"""Forms for the Restaurant Management System."""
from django import forms

from .models import (MenuCategory, MenuItem, Order, OrderItem, Table)


class MenuCategoryForm(forms.ModelForm):
    class Meta:
        model = MenuCategory
        fields = ['name', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class MenuItemForm(forms.ModelForm):
    class Meta:
        model = MenuItem
        fields = ['name', 'category', 'price', 'description', 'available']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class TableForm(forms.ModelForm):
    class Meta:
        model = Table
        fields = ['number', 'seats', 'status']


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['table', 'status', 'notes']
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 3}),
        }


class OrderItemForm(forms.ModelForm):
    class Meta:
        model = OrderItem
        fields = ['menu_item', 'quantity']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only available dishes can be added to a new order.
        self.fields['menu_item'].queryset = MenuItem.objects.filter(
            available=True).select_related('category')
