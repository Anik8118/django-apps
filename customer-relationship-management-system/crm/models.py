"""Models for the Customer Relationship Management System."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Sum
from django.urls import reverse
from django.utils import timezone


class Customer(models.Model):
    """A person or company the business deals with."""
    STATUS_CHOICES = [
        ('lead', 'Lead'),
        ('prospect', 'Prospect'),
        ('customer', 'Customer'),
        ('inactive', 'Inactive'),
    ]
    SOURCE_CHOICES = [
        ('website', 'Website'),
        ('referral', 'Referral'),
        ('social_media', 'Social Media'),
        ('cold_call', 'Cold Call'),
        ('walk_in', 'Walk-in'),
        ('other', 'Other'),
    ]
    name = models.CharField(
        max_length=150, help_text='Person or company name')
    company = models.CharField(max_length=150, blank=True)
    email = models.EmailField(
        unique=True,
        help_text='One customer per email address — duplicates '
                  'are not allowed')
    phone = models.CharField(max_length=20)
    address = models.TextField(blank=True)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='lead')
    source = models.CharField(
        max_length=20, choices=SOURCE_CHOICES, default='other')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        if self.company:
            return f'{self.name} ({self.company})'
        return self.name

    def get_absolute_url(self):
        return reverse('customer_detail', args=[self.pk])

    @property
    def contact_count(self):
        return self.contacts.count()

    @property
    def deal_count(self):
        return self.deals.count()

    @property
    def open_deal_count(self):
        return self.deals.filter(
            stage__in=Deal.OPEN_STAGES).count()

    @property
    def open_deal_value(self):
        """Total value of this customer's open deals."""
        total = self.deals.filter(
            stage__in=Deal.OPEN_STAGES).aggregate(
            total=Sum('value'))['total']
        return total or Decimal('0.00')

    @property
    def won_deal_value(self):
        total = self.deals.filter(stage='won').aggregate(
            total=Sum('value'))['total']
        return total or Decimal('0.00')

    @property
    def interaction_count(self):
        return self.interactions.count()

    @property
    def overdue_follow_up_count(self):
        return self.interactions.filter(
            follow_up_date__lt=timezone.localdate()).count()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Contact(models.Model):
    """One person at a customer — a point of contact."""
    customer = models.ForeignKey(
        Customer, on_delete=models.CASCADE, related_name='contacts')
    name = models.CharField(max_length=150)
    role = models.CharField(
        max_length=100, blank=True,
        help_text='e.g. Purchasing Manager, CEO')
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(
                fields=['customer', 'email'],
                name='unique_contact_email_per_customer'),
        ]

    def __str__(self):
        return f'{self.name} — {self.customer.name}'

    def get_absolute_url(self):
        return reverse('contact_detail', args=[self.pk])

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Deal(models.Model):
    """A sales opportunity with one customer.

    Business rules (enforced here and covered by tests):
    - a closed deal (Won or Lost) cannot be edited or
      re-opened — it is part of the sales record
    - an open deal's expected close date cannot be in the
      past
    - deal value cannot be negative and probability must
      be between 0 and 100
    """
    STAGE_CHOICES = [
        ('lead', 'Lead'),
        ('qualified', 'Qualified'),
        ('proposal', 'Proposal'),
        ('negotiation', 'Negotiation'),
        ('won', 'Won'),
        ('lost', 'Lost'),
    ]
    OPEN_STAGES = ['lead', 'qualified', 'proposal', 'negotiation']
    CLOSED_STAGES = ['won', 'lost']
    customer = models.ForeignKey(
        Customer, on_delete=models.PROTECT, related_name='deals')
    title = models.CharField(
        max_length=200,
        help_text='e.g. Annual garment supply contract')
    value = models.DecimalField(
        max_digits=12, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Deal value in BDT')
    stage = models.CharField(
        max_length=20, choices=STAGE_CHOICES, default='lead')
    probability = models.PositiveIntegerField(
        default=10,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text='Chance of winning, 0–100%')
    expected_close_date = models.DateField(
        help_text='When this deal is expected to close')
    closed_at = models.DateTimeField(
        null=True, blank=True,
        help_text='When the deal was won or lost')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['expected_close_date']

    def __str__(self):
        return f'{self.title} — {self.customer.name}'

    def get_absolute_url(self):
        return reverse('deal_detail', args=[self.pk])

    @property
    def is_open(self):
        return self.stage in self.OPEN_STAGES

    @property
    def is_closed(self):
        return self.stage in self.CLOSED_STAGES

    @property
    def expected_value(self):
        """Value weighted by win probability."""
        return (self.value * Decimal(self.probability)
                / Decimal('100'))

    @property
    def value_display(self):
        return f'৳{self.value:,.0f}'

    def clean(self):
        if (self.is_open and self.expected_close_date
                and self.expected_close_date
                < timezone.localdate()):
            raise ValidationError(
                'An open deal cannot have an expected close date '
                'in the past.')

    def save(self, *args, **kwargs):
        if self.pk:
            old = Deal.objects.filter(pk=self.pk).first()
            if old is not None and old.is_closed:
                # A closed deal is part of the sales record:
                # it cannot be edited or re-opened.
                raise ValidationError(
                    'This deal is '
                    f'{old.get_stage_display().lower()} — closed '
                    'deals cannot be edited or re-opened.')
        if self.is_closed and not self.closed_at:
            self.closed_at = timezone.now()
        self.full_clean()
        super().save(*args, **kwargs)


class Interaction(models.Model):
    """One logged activity with a customer: a call, email,
    meeting or note, optionally tied to a deal."""
    TYPE_CHOICES = [
        ('call', 'Call'),
        ('email', 'Email'),
        ('meeting', 'Meeting'),
        ('note', 'Note'),
    ]
    customer = models.ForeignKey(
        Customer, on_delete=models.CASCADE,
        related_name='interactions')
    deal = models.ForeignKey(
        Deal, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='interactions')
    interaction_type = models.CharField(
        max_length=20, choices=TYPE_CHOICES, default='call')
    subject = models.CharField(max_length=200)
    notes = models.TextField(blank=True)
    interaction_date = models.DateTimeField(default=timezone.now)
    follow_up_date = models.DateField(
        null=True, blank=True,
        help_text='When to follow up — must be today or later')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-interaction_date']

    def __str__(self):
        return (f'{self.get_interaction_type_display()}: '
                f'{self.subject} — {self.customer.name}')

    def get_absolute_url(self):
        return reverse('interaction_detail', args=[self.pk])

    @property
    def is_overdue(self):
        """A follow-up date in the past that is still open."""
        return (self.follow_up_date is not None
                and self.follow_up_date < timezone.localdate())

    def clean(self):
        if (self.interaction_date
                and self.interaction_date > timezone.now()):
            raise ValidationError(
                'An interaction cannot be dated in the future — '
                'log it after it happens.')
        if (self.follow_up_date
                and self.follow_up_date < timezone.localdate()):
            raise ValidationError(
                'Follow-up date cannot be in the past.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
