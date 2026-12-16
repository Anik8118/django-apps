"""Models for the Restaurant Management System."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse

ACTIVE_ORDER_STATUSES = ('pending', 'preparing', 'served')


class MenuCategory(models.Model):
    """A menu category, e.g. Starters, Main Course, Desserts, Drinks."""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'menu categories'

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('menu_list')

    @property
    def item_count(self):
        return self.items.count()


class MenuItem(models.Model):
    """One dish or drink on the menu."""
    name = models.CharField(max_length=200)
    category = models.ForeignKey(
        MenuCategory, on_delete=models.PROTECT, related_name='items')
    price = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField(blank=True)
    available = models.BooleanField(
        default=True,
        help_text='Uncheck to hide the item from new orders')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['category__name', 'name']

    def __str__(self):
        return f'{self.name} (৳{self.price})'

    def get_absolute_url(self):
        return reverse('menu_list')

    def clean(self):
        if self.price is not None and self.price < 0:
            raise ValidationError(
                {'price': 'Price cannot be negative.'})


class Table(models.Model):
    """A dining table in the restaurant."""
    STATUS_CHOICES = [
        ('free', 'Free'),
        ('occupied', 'Occupied'),
        ('reserved', 'Reserved'),
    ]
    number = models.PositiveIntegerField(
        unique=True, help_text='Table number, e.g. 1, 2, 3')
    seats = models.PositiveIntegerField(
        help_text='How many guests can sit here')
    status = models.CharField(
        max_length=10, choices=STATUS_CHOICES, default='free')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['number']

    def __str__(self):
        return f'Table {self.number} ({self.seats} seats)'

    def get_absolute_url(self):
        return reverse('table_list')

    def clean(self):
        if self.seats is not None and self.seats <= 0:
            raise ValidationError(
                {'seats': 'A table must seat at least one guest.'})

    @property
    def has_active_order(self):
        return self.orders.filter(
            status__in=ACTIVE_ORDER_STATUSES).exists()

    @property
    def active_order(self):
        return self.orders.filter(
            status__in=ACTIVE_ORDER_STATUSES).order_by('-created_at').first()


class Order(models.Model):
    """One customer's order for a table."""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('preparing', 'Preparing'),
        ('served', 'Served'),
        ('paid', 'Paid'),
        ('cancelled', 'Cancelled'),
    ]
    table = models.ForeignKey(
        Table, on_delete=models.PROTECT, related_name='orders')
    status = models.CharField(
        max_length=10, choices=STATUS_CHOICES, default='pending')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Order #{self.pk} — {self.table} ({self.get_status_display()})'

    def get_absolute_url(self):
        return reverse('order_detail', args=[self.pk])

    @property
    def is_active(self):
        return self.status in ACTIVE_ORDER_STATUSES

    @property
    def total(self):
        """Total bill, auto-calculated from the order items."""
        return sum((item.line_total for item in self.order_items.all()),
                   Decimal('0'))

    @property
    def item_count(self):
        return sum(item.quantity for item in self.order_items.all())

    def _sync_table_status(self):
        """Keep the table status in step with the order.

        A new order occupies a free table; when the last active order
        for a table is paid or cancelled, the table is free again.
        """
        if self.is_active:
            if self.table.status == 'free':
                self.table.status = 'occupied'
                self.table.save(update_fields=['status'])
        else:
            other_active = self.table.orders.filter(
                status__in=ACTIVE_ORDER_STATUSES).exclude(pk=self.pk)
            if not other_active.exists() and self.table.status == 'occupied':
                self.table.status = 'free'
                self.table.save(update_fields=['status'])

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self._sync_table_status()


class OrderItem(models.Model):
    """One line of an order: a menu item and how many were ordered.

    The unit price is snapshotted when the line is added, so later
    menu price changes never rewrite an old bill.
    """
    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, related_name='order_items')
    menu_item = models.ForeignKey(
        MenuItem, on_delete=models.PROTECT, related_name='order_items')
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True,
        help_text='Price at order time; filled in automatically')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f'{self.quantity} x {self.menu_item.name}'

    def clean(self):
        if self.quantity is not None and self.quantity <= 0:
            raise ValidationError(
                {'quantity': 'Quantity must be greater than zero.'})
        if (self.menu_item_id and self.pk is None
                and not self.menu_item.available):
            raise ValidationError(
                {'menu_item': f'"{self.menu_item.name}" is not '
                 'available right now.'})

    def save(self, *args, **kwargs):
        if self.unit_price is None:
            self.unit_price = self.menu_item.price
        if self.pk is None:
            self.full_clean()
        super().save(*args, **kwargs)

    @property
    def line_total(self):
        return (self.unit_price or Decimal('0')) * self.quantity
