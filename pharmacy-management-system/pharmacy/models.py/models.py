"""Models for the Pharmacy Management System."""
from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

# Medicines expiring within this many days count as "expiring soon".
EXPIRY_WARNING_DAYS = 30


class MedicineCategory(models.Model):
    """A category of medicines, e.g. Antibiotics, Painkillers."""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'medicine categories'

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('category_list')

    @property
    def medicine_count(self):
        return self.medicines.count()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Supplier(models.Model):
    """A supplier the pharmacy buys medicines from."""
    name = models.CharField(max_length=150)
    contact_person = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('supplier_detail', args=[self.pk])

    @property
    def medicine_count(self):
        return self.medicines.count()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Medicine(models.Model):
    """A medicine in stock."""
    name = models.CharField(max_length=150)
    generic_name = models.CharField(
        max_length=150,
        help_text='Generic / active ingredient name, e.g. Paracetamol')
    category = models.ForeignKey(
        MedicineCategory, on_delete=models.PROTECT,
        related_name='medicines')
    supplier = models.ForeignKey(
        Supplier, on_delete=models.PROTECT, related_name='medicines',
        blank=True, null=True)
    manufacturer = models.CharField(max_length=150, blank=True)
    price = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Selling price per unit in BDT')
    stock_quantity = models.PositiveIntegerField(
        default=0, help_text='Units currently in stock')
    low_stock_threshold = models.PositiveIntegerField(
        default=10,
        help_text='Warn when stock falls to this many units or fewer')
    expiry_date = models.DateField(
        help_text='Last day this medicine may be sold')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.generic_name})'

    def get_absolute_url(self):
        return reverse('medicine_detail', args=[self.pk])

    @property
    def is_expired(self):
        """True when the expiry date has passed."""
        return self.expiry_date < timezone.localdate()

    @property
    def days_to_expiry(self):
        return (self.expiry_date - timezone.localdate()).days

    @property
    def is_expiring_soon(self):
        """True when the medicine expires within the warning window
        (and has not expired yet)."""
        return 0 <= self.days_to_expiry <= EXPIRY_WARNING_DAYS

    @property
    def is_out_of_stock(self):
        return self.stock_quantity == 0

    @property
    def is_low_stock(self):
        """True when stock is at or below the low-stock threshold
        (but not zero — that is out of stock)."""
        return 0 < self.stock_quantity <= self.low_stock_threshold

    @property
    def stock_status(self):
        if self.is_expired:
            return 'Expired'
        if self.is_out_of_stock:
            return 'Out of stock'
        if self.is_low_stock:
            return 'Low stock'
        return 'In stock'

    @property
    def stock_value(self):
        return self.price * self.stock_quantity

    @property
    def total_sold(self):
        total = 0
        for item in self.sale_items.filter(
                sale__status='completed'):
            total += item.quantity
        return total

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Customer(models.Model):
    """A pharmacy customer."""
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return f'{self.first_name} {self.last_name}'

    def get_absolute_url(self):
        return reverse('customer_detail', args=[self.pk])

    @property
    def total_spent(self):
        total = Decimal('0.00')
        for sale in self.sales.filter(status='completed'):
            total += sale.total_amount
        return total

    @property
    def purchase_count(self):
        return self.sales.filter(status='completed').count()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Sale(models.Model):
    """A sale to a customer, made up of one or more sale items."""
    METHOD_CHOICES = [
        ('cash', 'Cash'),
        ('bkash', 'bKash'),
        ('card', 'Card'),
        ('bank', 'Bank Transfer'),
    ]
    STATUS_CHOICES = [
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    customer = models.ForeignKey(
        Customer, on_delete=models.PROTECT, related_name='sales',
        blank=True, null=True,
        help_text='Leave blank for a walk-in customer')
    sale_date = models.DateField(default=timezone.now)
    payment_method = models.CharField(
        max_length=10, choices=METHOD_CHOICES, default='cash')
    status = models.CharField(
        max_length=10, choices=STATUS_CHOICES, default='completed')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-sale_date', '-pk']

    def __str__(self):
        who = str(self.customer) if self.customer else 'Walk-in'
        return f'Sale #{self.pk} — {who} ({self.sale_date})'

    def get_absolute_url(self):
        return reverse('sale_detail', args=[self.pk])

    @property
    def total_amount(self):
        total = Decimal('0.00')
        for item in self.items.all():
            total += item.line_total
        return total

    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.all())

    def cancel(self):
        """Cancel a completed sale and return every sold unit to
        stock. A cancelled sale can never be cancelled again."""
        if self.status != 'completed':
            raise ValidationError(
                'Only a completed sale can be cancelled '
                f'(this sale is {self.get_status_display()}).')
        for item in self.items.all():
            item.medicine.stock_quantity += item.quantity
            item.medicine.save(update_fields=['stock_quantity'])
        self.status = 'cancelled'
        self.save()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class SaleItem(models.Model):
    """One medicine line on a sale."""
    sale = models.ForeignKey(
        Sale, on_delete=models.CASCADE, related_name='items')
    medicine = models.ForeignKey(
        Medicine, on_delete=models.PROTECT,
        related_name='sale_items')
    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(
        max_digits=10, decimal_places=2, blank=True, null=True,
        help_text='Price per unit at the time of sale; defaults to '
                  'the medicine price')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['pk']

    def __str__(self):
        return (f'{self.quantity} x {self.medicine.name} '
                f'on Sale #{self.sale_id}')

    def get_absolute_url(self):
        return reverse('sale_detail', args=[self.sale_id])

    @property
    def line_total(self):
        price = self.unit_price if self.unit_price is not None \
            else self.medicine.price
        return price * self.quantity

    @property
    def _previous_quantity(self):
        """Quantity already recorded for this item, 0 for a new one."""
        if not self.pk:
            return 0
        old = SaleItem.objects.filter(pk=self.pk).first()
        return old.quantity if old else 0

    def clean(self):
        if not self.medicine_id or not self.quantity:
            return
        medicine = Medicine.objects.filter(
            pk=self.medicine_id).first()
        if medicine is None:
            return
        # Never sell an expired medicine.
        if medicine.is_expired:
            raise ValidationError(
                f'"{medicine.name}" expired on '
                f'{medicine.expiry_date:%d %b %Y} and cannot be sold.')
        # Never sell more than is in stock. When editing an item,
        # the units already on this item count as available.
        available = medicine.stock_quantity + self._previous_quantity
        if self.quantity > available:
            raise ValidationError(
                f'Only {available} unit(s) of "{medicine.name}" '
                f'are in stock, but {self.quantity} were requested.')

    def save(self, *args, **kwargs):
        if self.unit_price is None and self.medicine_id:
            self.unit_price = Medicine.objects.get(
                pk=self.medicine_id).price
        self.full_clean()
        previous = self._previous_quantity
        super().save(*args, **kwargs)
        # Adjust stock by the change in quantity, but only while
        # the sale is completed — a cancelled sale holds no stock.
        if self.sale.status == 'completed':
            change = self.quantity - previous
            if change:
                medicine = self.medicine
                medicine.stock_quantity -= change
                medicine.save(update_fields=['stock_quantity'])

    def delete(self, *args, **kwargs):
        # Removing an item from a completed sale returns its units
        # to stock.
        if self.sale.status == 'completed':
            medicine = self.medicine
            medicine.stock_quantity += self.quantity
            medicine.save(update_fields=['stock_quantity'])
        super().delete(*args, **kwargs)
