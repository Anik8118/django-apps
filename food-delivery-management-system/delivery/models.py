"""Models for the Food Delivery Management System."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse


class Restaurant(models.Model):
    """A restaurant that lists a menu and takes orders."""
    CUISINE_CHOICES = [
        ('Bangladeshi', 'Bangladeshi'),
        ('Chinese', 'Chinese'),
        ('Indian', 'Indian'),
        ('Fast Food', 'Fast Food'),
        ('Italian', 'Italian'),
        ('Thai', 'Thai'),
        ('Other', 'Other'),
    ]
    name = models.CharField(max_length=150)
    cuisine = models.CharField(
        max_length=20, choices=CUISINE_CHOICES,
        default='Bangladeshi')
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    rating = models.DecimalField(
        max_digits=3, decimal_places=2, default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00')),
                    MaxValueValidator(Decimal('5.00'))],
        help_text='Average rating, 0–5')
    is_open = models.BooleanField(
        default=True,
        help_text='Only open restaurants take new orders')
    opening_time = models.TimeField(null=True, blank=True)
    closing_time = models.TimeField(null=True, blank=True)
    delivery_fee = models.DecimalField(
        max_digits=8, decimal_places=2, default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Delivery fee in BDT charged on each order')
    min_order_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Minimum order amount in BDT')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('delivery:restaurant_detail',
                       args=[self.pk])

    @property
    def menu_item_count(self):
        return self.menu_items.count()

    @property
    def order_count(self):
        return self.orders.count()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Category(models.Model):
    """A menu category inside one restaurant, e.g. Starters."""
    name = models.CharField(max_length=100)
    restaurant = models.ForeignKey(
        Restaurant, on_delete=models.CASCADE,
        related_name='categories')
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['restaurant__name', 'name']
        constraints = [
            models.UniqueConstraint(
                fields=['restaurant', 'name'],
                name='unique_category_per_restaurant'),
        ]

    def __str__(self):
        return f'{self.name} ({self.restaurant.name})'

    def get_absolute_url(self):
        return reverse('delivery:restaurant_detail',
                       args=[self.restaurant.pk])

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class MenuItem(models.Model):
    """A single dish on a restaurant's menu.

    Business rules (enforced here and covered by tests):
    - price must be greater than 0
    """
    name = models.CharField(max_length=150)
    restaurant = models.ForeignKey(
        Restaurant, on_delete=models.CASCADE,
        related_name='menu_items')
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE,
        related_name='items')
    price = models.DecimalField(
        max_digits=10, decimal_places=2,
        help_text='Price in BDT')
    description = models.TextField(blank=True)
    is_available = models.BooleanField(
        default=True,
        help_text='Only available items can be ordered')
    is_veg = models.BooleanField(
        default=False, help_text='Vegetarian dish')
    preparation_time_minutes = models.PositiveIntegerField(
        default=20,
        help_text='Typical preparation time in minutes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['restaurant__name', 'category__name', 'name']

    def __str__(self):
        return f'{self.name} — {self.restaurant.name}'

    def get_absolute_url(self):
        return reverse('delivery:menuitem_list')

    @property
    def price_display(self):
        return f'\u09f3{self.price:,.0f}'

    def clean(self):
        if self.price is not None and self.price <= 0:
            raise ValidationError(
                {'price': 'Price must be greater than 0.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Customer(models.Model):
    """A customer who places food orders."""
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    email = models.EmailField(
        unique=True,
        help_text='One customer per email address — duplicates '
                  'are not allowed')
    address = models.TextField(blank=True)
    area = models.CharField(
        max_length=150, blank=True,
        help_text='e.g. Dhanmondi, Uttara, Mirpur')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('delivery:customer_detail', args=[self.pk])

    @property
    def order_count(self):
        return self.orders.count()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class DeliveryPartner(models.Model):
    """A rider who delivers orders."""
    VEHICLE_CHOICES = [
        ('Bike', 'Bike'),
        ('Cycle', 'Cycle'),
        ('Car', 'Car'),
    ]
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    vehicle_type = models.CharField(
        max_length=10, choices=VEHICLE_CHOICES, default='Bike')
    vehicle_number = models.CharField(max_length=30, blank=True)
    is_available = models.BooleanField(
        default=True,
        help_text='Only available partners can be assigned')
    is_active = models.BooleanField(
        default=True,
        help_text='Only active partners take deliveries')
    total_deliveries = models.PositiveIntegerField(
        default=0,
        help_text='Completed deliveries so far')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('delivery:partner_list')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Order(models.Model):
    """A food order placed by a customer at a restaurant.

    Business rules (enforced here and covered by tests):
    - delivery fee cannot be negative
    - a Delivered or Cancelled order cannot be cancelled
      again, and cannot move forward in the status flow
    """
    STATUS_CHOICES = [
        ('Placed', 'Placed'),
        ('Confirmed', 'Confirmed'),
        ('Preparing', 'Preparing'),
        ('Out for Delivery', 'Out for Delivery'),
        ('Delivered', 'Delivered'),
        ('Cancelled', 'Cancelled'),
    ]
    STATUS_FLOW = ['Placed', 'Confirmed', 'Preparing',
                   'Out for Delivery', 'Delivered']
    customer = models.ForeignKey(
        Customer, on_delete=models.CASCADE,
        related_name='orders')
    restaurant = models.ForeignKey(
        Restaurant, on_delete=models.CASCADE,
        related_name='orders')
    delivery_partner = models.ForeignKey(
        DeliveryPartner, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='orders')
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='Placed')
    delivery_address = models.TextField()
    notes = models.TextField(blank=True)
    delivery_fee = models.DecimalField(
        max_digits=8, decimal_places=2, default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Delivery fee in BDT')
    order_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-order_date']

    def __str__(self):
        return (f'Order #{self.pk} — {self.customer.name} at '
                f'{self.restaurant.name} ({self.status})')

    def get_absolute_url(self):
        return reverse('delivery:order_detail', args=[self.pk])

    @property
    def items_total(self):
        """Sum of all order line totals, before delivery fee."""
        return sum((item.line_total for item in self.items.all()),
                   Decimal('0.00'))

    @property
    def total_amount(self):
        """Items total plus the delivery fee."""
        return self.items_total + self.delivery_fee

    def can_cancel(self):
        """False once the order is Delivered or Cancelled."""
        return self.status not in ('Delivered', 'Cancelled')

    def next_status(self):
        """The next step in the flow, or None at the end."""
        if self.status in self.STATUS_FLOW:
            index = self.STATUS_FLOW.index(self.status)
            if index + 1 < len(self.STATUS_FLOW):
                return self.STATUS_FLOW[index + 1]
        return None

    def can_advance(self):
        return self.next_status() is not None

    def clean(self):
        if (self.delivery_fee is not None
                and self.delivery_fee < 0):
            raise ValidationError(
                {'delivery_fee':
                 'Delivery fee cannot be negative.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class OrderItem(models.Model):
    """One menu item line inside an order.

    Business rules (enforced here and covered by tests):
    - quantity must be at least 1
    - the menu item must belong to the same restaurant as
      the order
    - unit_price defaults to the menu item's current price
    """
    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, related_name='items')
    menu_item = models.ForeignKey(
        MenuItem, on_delete=models.CASCADE,
        related_name='order_items')
    quantity = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Price per item in BDT')

    class Meta:
        ordering = ['id']

    def __str__(self):
        return (f'{self.quantity} x {self.menu_item.name} '
                f'— Order #{self.order_id}')

    @property
    def line_total(self):
        return self.quantity * self.unit_price

    def clean(self):
        if self.quantity is not None and self.quantity < 1:
            raise ValidationError(
                {'quantity': 'Quantity must be at least 1.'})
        # Use the order object (not order_id): during inline
        # formset validation the parent order is still unsaved,
        # so order_id is None even though the order is set.
        try:
            order = self.order
        except Order.DoesNotExist:
            order = None
        if order is not None and self.menu_item_id:
            if (self.menu_item.restaurant_id
                    != order.restaurant_id):
                raise ValidationError(
                    'This menu item belongs to a different '
                    'restaurant than the order.')

    def save(self, *args, **kwargs):
        if (not self.unit_price and self.menu_item_id):
            self.unit_price = self.menu_item.price
        self.full_clean()
        super().save(*args, **kwargs)
