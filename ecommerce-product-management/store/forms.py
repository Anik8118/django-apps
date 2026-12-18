"""Forms for the E-commerce Product Management System."""
from django import forms
from django.forms import inlineformset_factory

from .models import Category, Customer, Order, OrderItem, Product


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['name', 'category', 'sku', 'price', 'stock_quantity',
                  'description', 'image_url', 'is_active']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ['first_name', 'last_name', 'email', 'phone', 'address']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
        }


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['customer', 'status', 'notes']
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 3}),
        }


class OrderItemForm(forms.ModelForm):
    # Unit price is optional: when left blank it is filled in from
    # the product's current price.
    unit_price = forms.DecimalField(required=False, max_digits=10,
                                    decimal_places=2)

    class Meta:
        model = OrderItem
        fields = ['product', 'quantity', 'unit_price']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only active products can be picked for a new order item.
        if self.instance.pk is None:
            self.fields['product'].queryset = Product.objects.filter(
                is_active=True).select_related('category')

    def clean(self):
        cleaned_data = super().clean()
        product = cleaned_data.get('product')
        if product is not None and not cleaned_data.get('unit_price'):
            cleaned_data['unit_price'] = product.price
        return cleaned_data


OrderItemFormSet = inlineformset_factory(
    Order, OrderItem, form=OrderItemForm, extra=3, can_delete=False)
