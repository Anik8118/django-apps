"""Forms for the Food Delivery Management System."""
from django import forms
from django.forms import inlineformset_factory

from .models import (Category, Customer, DeliveryPartner,
                     MenuItem, Order, OrderItem, Restaurant)


class RestaurantForm(forms.ModelForm):
    class Meta:
        model = Restaurant
        fields = ['name', 'cuisine', 'address', 'phone', 'email',
                  'rating', 'is_open', 'opening_time',
                  'closing_time', 'delivery_fee',
                  'min_order_amount']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 2}),
            'opening_time': forms.TimeInput(
                attrs={'type': 'time'}),
            'closing_time': forms.TimeInput(
                attrs={'type': 'time'}),
        }


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'restaurant', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, restaurant=None, **kwargs):
        super().__init__(*args, **kwargs)
        if restaurant is not None:
            self.fields['restaurant'].initial = restaurant
            self.fields['restaurant'].queryset = (
                Restaurant.objects.filter(pk=restaurant.pk))


class MenuItemForm(forms.ModelForm):
    class Meta:
        model = MenuItem
        fields = ['name', 'restaurant', 'category', 'price',
                  'description', 'is_available', 'is_veg',
                  'preparation_time_minutes']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        restaurant_id = None
        if self.data.get('restaurant'):
            restaurant_id = self.data.get('restaurant')
        elif self.instance.pk:
            restaurant_id = self.instance.restaurant_id
        if restaurant_id:
            self.fields['category'].queryset = (
                Category.objects.filter(
                    restaurant_id=restaurant_id))


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ['name', 'phone', 'email', 'address', 'area']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 2}),
        }


class DeliveryPartnerForm(forms.ModelForm):
    class Meta:
        model = DeliveryPartner
        fields = ['name', 'phone', 'vehicle_type',
                  'vehicle_number', 'is_available', 'is_active']


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['customer', 'restaurant', 'delivery_address',
                  'notes']
        widgets = {
            'delivery_address': forms.Textarea(attrs={'rows': 2}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }


class OrderItemForm(forms.ModelForm):
    class Meta:
        model = OrderItem
        fields = ['menu_item', 'quantity']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Quantity is optional in the form: a blank quantity on a
        # chosen item means 1, and a blank quantity on an empty
        # extra form must not mark that form as changed (the
        # model default of 1 would, and then the empty extra
        # form would fail validation).
        self.fields['quantity'].required = False
        self.fields['quantity'].initial = None

    def clean(self):
        cleaned = super().clean()
        menu_item = cleaned.get('menu_item')
        if menu_item is not None and not menu_item.is_available:
            self.add_error(
                'menu_item',
                f'"{menu_item.name}" is not available right now.')
        if (menu_item is not None
                and cleaned.get('quantity') in (None, '')):
            cleaned['quantity'] = 1
        return cleaned


OrderItemFormSet = inlineformset_factory(
    Order, OrderItem, form=OrderItemForm, extra=3,
    can_delete=True)


class AssignPartnerForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['delivery_partner']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['delivery_partner'].queryset = (
            DeliveryPartner.objects.filter(
                is_available=True, is_active=True))
        self.fields['delivery_partner'].required = True
