"""Models for the E-commerce Product Management System."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.db.models import F
from django.urls import reverse

LOW_STOCK_THRESHOLD = 5

CANCELLABLE_STATUSES = ('pending', 'processing')


class Category(models.Model):
    """A product category, e.g. Electronics, Clothing, Groceries."""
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


class Product(models.Model):
    """A sellable product with a price and a stock quantity."""
    name = models.CharField(max_length=200)
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name='products')
    sku = models.CharField(
        max_length=50, unique=True,
        help_text='Stock keeping unit, e.g. ELEC-0001')
    price = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))])
    stock_quantity = models.IntegerField(
        default=0, validators=[MinValueValidator(0)])
    description = models.TextField(blank=True)
    image_url = models.URLField(
        blank=True, help_text='Link to a product image')
    is_active = models.BooleanField(
        default=True,
        help_text='Uncheck to hide the product from new orders')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.sku})'

    def get_absolute_url(self):
        return reverse('product_detail', args=[self.pk])

    @property
    def is_low_stock(self):
        return 0 < self.stock_quantity <= LOW_STOCK_THRESHOLD

    @property
    def is_out_of_stock(self):
        return self.stock_quantity <= 0

    @property
    def stock_status(self):
        """'in', 'low' or 'out' — used for badges and filters."""
        if self.stock_quantity <= 0:
            return 'out'
        if self.stock_quantity <= LOW_STOCK_THRESHOLD:
            return 'low'
        return 'in'

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Customer(models.Model):
    """A customer who places orders."""
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20)
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return f'{self.first_name} {self.last_name}'

    def get_absolute_url(self):
        return reverse('customer_detail', args=[self.pk])

    @property
    def order_count(self):
        return self.orders.count()

    @property
    def total_spent(self):
        """Total of all non-cancelled orders placed by this customer."""
        total = Decimal('0.00')
        for order in self.orders.exclude(
                status='cancelled').prefetch_related('items'):
            total += order.total
        return total

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Order(models.Model):
    """A customer order made up of one or more order items."""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]
    customer = models.ForeignKey(
        Customer, on_delete=models.PROTECT, related_name='orders')
    status = models.CharField(
        max_length=10, choices=STATUS_CHOICES, default='pending')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return (f'Order #{self.pk} — {self.customer} '
                f'({self.get_status_display()})')

    def get_absolute_url(self):
        return reverse('order_detail', args=[self.pk])

    @property
    def total(self):
        """Sum of all item subtotals."""
        total = Decimal('0.00')
        for item in self.items.all():
            total += item.subtotal
        return total

    @property
    def item_count(self):
        return sum(item.quantity for item in self.items.all())

    @property
    def can_cancel(self):
        return self.status in CANCELLABLE_STATUSES

    def clean(self):
        # A cancelled order cannot be reopened.
        if self.pk:
            old_status = Order.objects.filter(pk=self.pk).values_list(
                'status', flat=True).first()
            if old_status == 'cancelled' and self.status != 'cancelled':
                raise ValidationError(
                    'A cancelled order cannot be reopened.')

    def save(self, *args, **kwargs):
        self.full_clean()
        with transaction.atomic():
            if self.pk:
                old_status = Order.objects.filter(pk=self.pk).values_list(
                    'status', flat=True).first()
                # Cancelling an order returns its items to stock.
                if (old_status in CANCELLABLE_STATUSES
                        and self.status == 'cancelled'):
                    for item in self.items.all():
                        Product.objects.filter(
                            pk=item.product_id).update(
                            stock_quantity=F('stock_quantity')
                            + item.quantity)
            super().save(*args, **kwargs)

    def cancel(self):
        """Cancel a pending or processing order; stock is restored
        by save()."""
        if not self.can_cancel:
            raise ValidationError(
                f'Only pending or processing orders can be cancelled '
                f'(this order is {self.get_status_display()}).')
        self.status = 'cancelled'
        self.save()

    def delete(self, *args, **kwargs):
        # Delete items one by one so each returns its stock, unless
        # the order was already cancelled (stock already restored).
        for item in list(self.items.all()):
            item.delete()
        super().delete(*args, **kwargs)


class OrderItem(models.Model):
    """One line of an order: a product, a quantity, a unit price."""
    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name='order_items')
    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['pk']

    def __str__(self):
        return f'{self.quantity} x {self.product.name} @ {self.unit_price}'

    @property
    def subtotal(self):
        return self.quantity * self.unit_price

    def clean(self):
        # An order cannot be placed for more than the available stock.
        # Stock already held by this item (when editing) counts as
        # available to it.
        if self.product_id and self.quantity:
            product = Product.objects.filter(pk=self.product_id).first()
            if product is not None:
                available = product.stock_quantity
                if self.pk:
                    old = OrderItem.objects.filter(pk=self.pk).first()
                    if old and old.product_id == self.product_id:
                        available += old.quantity
                if self.quantity > available:
                    raise ValidationError(
                        {'quantity': f'Only {available} unit(s) of '
                         f'{product.name} in stock.'})
        # No items can be added to a cancelled order.
        if self.order_id:
            order = Order.objects.filter(pk=self.order_id).first()
            if order is not None and order.status == 'cancelled':
                raise ValidationError(
                    'Cannot add items to a cancelled order.')

    def save(self, *args, **kwargs):
        # Capture the current price when no unit price was given.
        if self.unit_price in (None, '') and self.product_id:
            self.unit_price = Product.objects.get(
                pk=self.product_id).price
        self.full_clean()
        with transaction.atomic():
            # Re-check stock under a row lock: the authoritative
            # overselling guard, also for items saved together in
            # one order form.
            product = Product.objects.select_for_update().get(
                pk=self.product_id)
            if self.pk:
                old = OrderItem.objects.select_for_update().get(pk=self.pk)
                if old.product_id == self.product_id:
                    available = product.stock_quantity + old.quantity
                    if self.quantity > available:
                        raise ValidationError(
                            {'quantity': f'Only {available} unit(s) of '
                             f'{product.name} in stock.'})
                    delta = self.quantity - old.quantity
                    if delta:
                        product.stock_quantity -= delta
                        product.save(update_fields=['stock_quantity'])
                else:
                    if self.quantity > product.stock_quantity:
                        raise ValidationError(
                            {'quantity': f'Only '
                             f'{product.stock_quantity} unit(s) of '
                             f'{product.name} in stock.'})
                    old_product = Product.objects.select_for_update().get(
                        pk=old.product_id)
                    old_product.stock_quantity += old.quantity
                    old_product.save(update_fields=['stock_quantity'])
                    product.stock_quantity -= self.quantity
                    product.save(update_fields=['stock_quantity'])
            else:
                if self.quantity > product.stock_quantity:
                    raise ValidationError(
                        {'quantity': f'Only {product.stock_quantity} '
                         f'unit(s) of {product.name} in stock.'})
                product.stock_quantity -= self.quantity
                product.save(update_fields=['stock_quantity'])
            super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        # Removing an item returns its quantity to stock, unless the
        # order was already cancelled (stock already restored).
        with transaction.atomic():
            order = Order.objects.filter(pk=self.order_id).first()
            if order is not None and order.status != 'cancelled':
                Product.objects.filter(pk=self.product_id).update(
                    stock_quantity=F('stock_quantity') + self.quantity)
            super().delete(*args, **kwargs)
