"""Models for the Inventory Management System."""
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse


class Category(models.Model):
    """A category of products, e.g. Electronics, Groceries, Stationery."""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'categories'

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('category_list')

    @property
    def product_count(self):
        return self.products.count()


class Supplier(models.Model):
    """A supplier who provides products to the store."""
    name = models.CharField(max_length=200)
    contact_person = models.CharField(max_length=200, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('supplier_list')

    @property
    def product_count(self):
        return self.products.count()


class Product(models.Model):
    """One stocked product in the inventory."""
    sku = models.CharField(
        max_length=50, unique=True,
        help_text='Unique stock keeping unit, e.g. INV-001')
    name = models.CharField(max_length=200)
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name='products')
    supplier = models.ForeignKey(
        Supplier, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='products')
    description = models.TextField(blank=True)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    quantity_in_stock = models.PositiveIntegerField(default=0)
    reorder_level = models.PositiveIntegerField(
        default=5,
        help_text='Alert when stock falls to this level or below.')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.sku})'

    def get_absolute_url(self):
        return reverse('product_detail', args=[self.pk])

    @property
    def stock_value(self):
        return self.unit_price * self.quantity_in_stock

    @property
    def is_low_stock(self):
        return self.quantity_in_stock <= self.reorder_level

    def clean(self):
        if self.unit_price is not None and self.unit_price <= 0:
            raise ValidationError(
                {'unit_price': 'Unit price must be greater than zero.'})


class StockMovement(models.Model):
    """A stock in / stock out / adjustment record for a product."""
    MOVEMENT_TYPES = [
        ('in', 'Stock In'),
        ('out', 'Stock Out'),
        ('adjustment', 'Adjustment'),
    ]
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name='movements')
    movement_type = models.CharField(max_length=10, choices=MOVEMENT_TYPES)
    quantity = models.PositiveIntegerField(
        help_text='For adjustments, the new total stock quantity.')
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return (f'{self.get_movement_type_display()} — {self.product.name} '
                f'x{self.quantity} ({self.created_at:%Y-%m-%d %H:%M})')

    def clean(self):
        if self.movement_type == 'out' and self.product_id:
            if self.quantity > self.product.quantity_in_stock:
                raise ValidationError({
                    'quantity': (
                        f'Cannot take out {self.quantity} units — only '
                        f'{self.product.quantity_in_stock} in stock.')})

    def save(self, *args, **kwargs):
        """Apply the movement to the product stock, then save the record."""
        is_new = self.pk is None
        self.full_clean()
        super().save(*args, **kwargs)
        if is_new:
            if self.movement_type == 'in':
                self.product.quantity_in_stock += self.quantity
            elif self.movement_type == 'out':
                self.product.quantity_in_stock -= self.quantity
            elif self.movement_type == 'adjustment':
                self.product.quantity_in_stock = self.quantity
            self.product.save(update_fields=['quantity_in_stock'])
