"""Models for the Real Estate Management System."""
import builtins
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q, Sum
from django.urls import reverse
from django.utils import timezone


class Agent(models.Model):
    """A property agent listing and showing properties."""
    name = models.CharField(max_length=150)
    email = models.EmailField(
        unique=True,
        help_text='One agent per email address — duplicates '
                  'are not allowed')
    phone = models.CharField(max_length=20)
    agency = models.CharField(
        max_length=150, blank=True,
        help_text='e.g. Dhaka Homes Realty')
    commission_rate = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal('2.00'),
        validators=[MinValueValidator(Decimal('0.00')),
                    MaxValueValidator(Decimal('100.00'))],
        help_text='Commission rate in percent, 0–100')
    is_active = models.BooleanField(
        default=True,
        help_text='Only active agents can take new listings')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.agency or "Independent"})'

    def get_absolute_url(self):
        return reverse('agent_detail', args=[self.pk])

    @property
    def property_count(self):
        return self.properties.count()

    @property
    def available_property_count(self):
        return self.properties.filter(status='available').count()

    @property
    def deal_count(self):
        return self.deals.count()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Client(models.Model):
    """A buyer, renter or investor looking for a property."""
    CLIENT_TYPE_CHOICES = [
        ('buyer', 'Buyer'),
        ('renter', 'Renter'),
        ('investor', 'Investor'),
    ]
    name = models.CharField(max_length=150)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20)
    client_type = models.CharField(
        max_length=10, choices=CLIENT_TYPE_CHOICES,
        default='buyer')
    budget = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Budget in BDT')
    preferred_area = models.CharField(
        max_length=150, blank=True,
        help_text='e.g. Dhanmondi, Uttara, Mirpur')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} — {self.get_client_type_display()}'

    def get_absolute_url(self):
        return reverse('client_detail', args=[self.pk])

    @property
    def budget_display(self):
        return f'\u09f3{self.budget:,.0f}'

    @property
    def visit_count(self):
        return self.visits.count()

    @property
    def deal_count(self):
        return self.deals.count()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Property(models.Model):
    """A property listed for sale or rent.

    Business rules (enforced here and covered by tests):
    - price and area must be positive
    - bedrooms and bathrooms cannot be negative
    """
    TYPE_CHOICES = [
        ('flat', 'Flat / Apartment'),
        ('house', 'House'),
        ('plot', 'Plot / Land'),
        ('commercial', 'Commercial'),
        ('shop', 'Shop / Office'),
    ]
    PURPOSE_CHOICES = [
        ('sale', 'Sale'),
        ('rent', 'Rent'),
    ]
    STATUS_CHOICES = [
        ('available', 'Available'),
        ('booked', 'Booked'),
        ('sold', 'Sold'),
        ('rented', 'Rented'),
    ]
    title = models.CharField(
        max_length=200,
        help_text='e.g. 3-bed flat in Dhanmondi')
    property_type = models.CharField(
        max_length=20, choices=TYPE_CHOICES, default='flat')
    purpose = models.CharField(
        max_length=10, choices=PURPOSE_CHOICES, default='sale')
    price = models.DecimalField(
        max_digits=12, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text='Price in BDT (sale price or monthly rent)')
    area_sqft = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text='Area in square feet')
    bedrooms = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        help_text='Number of bedrooms (0 for plots/shops)')
    bathrooms = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        help_text='Number of bathrooms')
    location = models.CharField(
        max_length=150,
        help_text='Area, e.g. Dhanmondi, Uttara, Mirpur, '
                  'Bashundhara R/A')
    address = models.TextField(blank=True)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES,
        default='available')
    agent = models.ForeignKey(
        Agent, on_delete=models.PROTECT,
        related_name='properties')
    description = models.TextField(blank=True)
    listed_date = models.DateField(default=timezone.localdate)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-listed_date', 'title']
        verbose_name_plural = 'properties'

    def __str__(self):
        return (f'{self.title} — {self.get_property_type_display()} '
                f'in {self.location}')

    def get_absolute_url(self):
        return reverse('property_detail', args=[self.pk])

    @property
    def price_display(self):
        return f'\u09f3{self.price:,.0f}'

    @property
    def is_available(self):
        return self.status in ('available', 'booked')

    @property
    def is_closed(self):
        return self.status in ('sold', 'rented')

    @property
    def visit_count(self):
        return self.visits.count()

    @property
    def inquiry_count(self):
        return self.inquiries.count()

    @property
    def deal_count(self):
        return self.deals.count()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Inquiry(models.Model):
    """An enquiry about a property from a prospective client.

    Business rules (enforced here and covered by tests):
    - the same email + phone cannot enquire twice about the
      same property
    """
    STATUS_CHOICES = [
        ('new', 'New'),
        ('contacted', 'Contacted'),
        ('visited', 'Visited'),
        ('closed', 'Closed'),
    ]
    property = models.ForeignKey(
        Property, on_delete=models.CASCADE,
        related_name='inquiries')
    client = models.ForeignKey(
        Client, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='inquiries',
        help_text='Linked client, if already registered')
    name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    message = models.TextField(
        blank=True,
        help_text='e.g. Is the flat still available? Can I '
                  'visit on Friday?')
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='new')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['property', 'email', 'phone'],
                name='unique_inquiry_per_property'),
        ]
        verbose_name_plural = 'inquiries'

    def __str__(self):
        return (f'{self.name} about "{self.property.title}" '
                f'({self.get_status_display()})')

    def get_absolute_url(self):
        return reverse('inquiry_detail', args=[self.pk])

    def clean(self):
        if self.property_id and self.email and self.phone:
            clash = Inquiry.objects.filter(
                property_id=self.property_id,
                email__iexact=self.email,
                phone=self.phone)
            if self.pk:
                clash = clash.exclude(pk=self.pk)
            if clash.exists():
                raise ValidationError(
                    'This email and phone have already enquired '
                    'about this property.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class SiteVisit(models.Model):
    """A booked site visit to view a property.

    Business rules (enforced here and covered by tests):
    - a visit cannot be booked in the past
    - a Sold or Rented property cannot be booked for a new
      visit
    - the same property cannot be double-booked at the same
      time (cancelling a visit frees the slot)
    """
    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('no_show', 'No Show'),
    ]
    property = models.ForeignKey(
        Property, on_delete=models.CASCADE,
        related_name='visits')
    client = models.ForeignKey(
        Client, on_delete=models.CASCADE,
        related_name='visits')
    agent = models.ForeignKey(
        Agent, on_delete=models.PROTECT,
        related_name='visits')
    scheduled_at = models.DateTimeField(
        help_text='Date and time of the site visit')
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES,
        default='scheduled')
    notes = models.TextField(blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['scheduled_at']
        constraints = [
            models.UniqueConstraint(
                fields=['property', 'scheduled_at'],
                condition=Q(status__in=['scheduled',
                                        'completed']),
                name='unique_property_visit_slot'),
        ]

    def __str__(self):
        return (f'{self.client.name} visits '
                f'"{self.property.title}" — '
                f'{self.scheduled_at:%d %b %Y, %I:%M %p}')

    def get_absolute_url(self):
        return reverse('visit_detail', args=[self.pk])

    @builtins.property
    def is_open(self):
        return self.status == 'scheduled'

    @builtins.property
    def is_completed(self):
        return self.status == 'completed'

    def clean(self):
        if (self.status == 'scheduled' and self.scheduled_at
                and self.scheduled_at < timezone.now()):
            raise ValidationError(
                'A site visit cannot be booked in the past.')
        if (self._state.adding and self.property_id
                and self.property.is_closed):
            raise ValidationError(
                'This property is '
                f'{self.property.get_status_display()} — it '
                'cannot be booked for a new site visit.')
        if (self.property_id and self.scheduled_at
                and self.status in ('scheduled', 'completed')):
            clash = SiteVisit.objects.filter(
                property_id=self.property_id,
                scheduled_at=self.scheduled_at,
                status__in=('scheduled', 'completed'))
            if self.pk:
                clash = clash.exclude(pk=self.pk)
            if clash.exists():
                raise ValidationError(
                    'This property already has a site visit at '
                    'this time — pick another slot.')

    def save(self, *args, **kwargs):
        if self.is_completed and not self.completed_at:
            self.completed_at = timezone.now()
        self.full_clean()
        super().save(*args, **kwargs)


class Deal(models.Model):
    """A sale or rental deal agreed on a property.

    Business rules (enforced here and covered by tests):
    - agreed price must be positive
    - a deal cannot be created on a Sold or Rented property
    - completing a deal marks the property Sold (sale) or
      Rented (rent)
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    property = models.ForeignKey(
        Property, on_delete=models.PROTECT,
        related_name='deals')
    client = models.ForeignKey(
        Client, on_delete=models.CASCADE,
        related_name='deals')
    agent = models.ForeignKey(
        Agent, on_delete=models.PROTECT,
        related_name='deals')
    agreed_price = models.DecimalField(
        max_digits=12, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text='Agreed price in BDT')
    commission = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Agent commission in BDT')
    deal_date = models.DateField(default=timezone.localdate)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='pending')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-deal_date']

    def __str__(self):
        return (f'Deal: "{self.property.title}" for '
                f'{self.client.name} — '
                f'\u09f3{self.agreed_price:,.0f}')

    def get_absolute_url(self):
        return reverse('deal_detail', args=[self.pk])

    @builtins.property
    def price_display(self):
        return f'\u09f3{self.agreed_price:,.0f}'

    @builtins.property
    def is_completed(self):
        return self.status == 'completed'

    def clean(self):
        if (self._state.adding and self.property_id
                and self.property.is_closed):
            raise ValidationError(
                'This property is '
                f'{self.property.get_status_display()} — a new '
                'deal cannot be created on it.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
        if (self.status == 'completed'
                and self.property.status in ('available',
                                            'booked')):
            self.property.status = (
                'sold' if self.property.purpose == 'sale'
                else 'rented')
            self.property.save()

    @classmethod
    def total_completed_value(cls):
        total = cls.objects.filter(
            status='completed').aggregate(
            total=Sum('agreed_price'))['total']
        return total or Decimal('0.00')
