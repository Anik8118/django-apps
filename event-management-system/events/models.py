"""Models for the Event Management System."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q, Sum
from django.urls import reverse
from django.utils import timezone


class Category(models.Model):
    """An event category, e.g. Conference, Concert, Workshop."""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'categories'

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('category_detail', args=[self.pk])

    @property
    def event_count(self):
        return self.events.count()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Organizer(models.Model):
    """A person or organisation that runs events."""
    name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    organization = models.CharField(
        max_length=150, blank=True,
        help_text='Company or organisation, if any')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        if self.organization:
            return f'{self.name} ({self.organization})'
        return self.name

    def get_absolute_url(self):
        return reverse('organizer_detail', args=[self.pk])

    @property
    def event_count(self):
        return self.events.count()

    @property
    def upcoming_event_count(self):
        return self.events.filter(status='upcoming').count()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Event(models.Model):
    """One event: a conference, concert, workshop, meetup, ..."""
    STATUS_CHOICES = [
        ('upcoming', 'Upcoming'),
        ('ongoing', 'Ongoing'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    title = models.CharField(
        max_length=200, help_text='e.g. Dhaka Tech Conference 2027')
    description = models.TextField(
        help_text='What the event is about')
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name='events')
    organizer = models.ForeignKey(
        Organizer, on_delete=models.PROTECT, related_name='events')
    venue = models.CharField(
        max_length=200, help_text='Where it takes place, e.g. '
        'Bangabandhu International Conference Center, Dhaka')
    start_datetime = models.DateTimeField()
    end_datetime = models.DateTimeField()
    capacity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        help_text='Maximum number of attendees')
    ticket_price = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Price per ticket in BDT (0 for a free event)')
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='upcoming')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['start_datetime']

    def __str__(self):
        return f'{self.title} — {self.start_datetime:%d %b %Y}'

    def get_absolute_url(self):
        return reverse('event_detail', args=[self.pk])

    @property
    def confirmed_registrations(self):
        return self.registrations.filter(status='confirmed')

    @property
    def tickets_sold(self):
        """Tickets sold through confirmed registrations."""
        total = self.confirmed_registrations.aggregate(
            total=Sum('number_of_tickets'))['total']
        return total or 0

    @property
    def seats_available(self):
        return max(self.capacity - self.tickets_sold, 0)

    @property
    def is_full(self):
        return self.tickets_sold >= self.capacity

    @property
    def is_past(self):
        """The event has already ended."""
        return self.end_datetime < timezone.now()

    @property
    def can_register(self):
        """Still accepting registrations."""
        return (self.status in ('upcoming', 'ongoing')
                and not self.is_past and not self.is_full)

    @property
    def revenue(self):
        """Money earned from confirmed registrations."""
        return self.tickets_sold * self.ticket_price

    @property
    def price_display(self):
        if self.ticket_price == 0:
            return 'Free'
        return f'৳{self.ticket_price:,.0f}'

    def clean(self):
        if (self.start_datetime and self.end_datetime
                and self.end_datetime <= self.start_datetime):
            raise ValidationError(
                'End date and time must be after the start date '
                'and time.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Registration(models.Model):
    """One attendee's booking for one event.

    Business rules (enforced here and covered by tests):
    - no registration for a past or cancelled event
    - no registration beyond the event's capacity
    - one email address cannot register twice for the same
      event while a confirmed registration exists
    - cancelling a registration frees its seats
    """
    STATUS_CHOICES = [
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
    ]
    event = models.ForeignKey(
        Event, on_delete=models.CASCADE,
        related_name='registrations')
    attendee_name = models.CharField(max_length=150)
    attendee_email = models.EmailField()
    attendee_phone = models.CharField(max_length=20)
    number_of_tickets = models.PositiveIntegerField(
        default=1, validators=[MinValueValidator(1)],
        help_text='How many tickets this booking is for')
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='confirmed')
    registered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-registered_at']
        constraints = [
            models.UniqueConstraint(
                fields=['event', 'attendee_email'],
                condition=Q(status='confirmed'),
                name='unique_confirmed_registration_per_email'),
        ]

    def __str__(self):
        return (f'{self.attendee_name} — {self.event.title} '
                f'({self.get_status_display()})')

    def get_absolute_url(self):
        return reverse('registration_detail', args=[self.pk])

    @property
    def total_price(self):
        return self.number_of_tickets * self.event.ticket_price

    def clean(self):
        if not self.event_id:
            return
        if self.status != 'confirmed':
            # A cancelled registration holds no seat and needs
            # no event checks.
            return
        # No new registrations for a past or cancelled event.
        if self.event.status in ('cancelled', 'completed'):
            raise ValidationError(
                'This event is '
                f'{self.event.get_status_display().lower()} — it '
                'is not accepting registrations.')
        if self.event.is_past:
            raise ValidationError(
                'This event has already ended — it is not '
                'accepting registrations.')
        # One email address, one confirmed registration per event.
        duplicates = Registration.objects.filter(
            event=self.event, attendee_email=self.attendee_email,
            status='confirmed')
        if self.pk:
            duplicates = duplicates.exclude(pk=self.pk)
        if duplicates.exists():
            raise ValidationError(
                'This email address is already registered for '
                'this event.')
        # Capacity: confirmed tickets already sold, plus this
        # booking, must not exceed the event's capacity.
        others = self.event.confirmed_registrations
        if self.pk:
            others = others.exclude(pk=self.pk)
        sold = others.aggregate(
            total=Sum('number_of_tickets'))['total'] or 0
        if sold + self.number_of_tickets > self.event.capacity:
            raise ValidationError(
                f'Only {self.event.capacity - sold} seat(s) left '
                f'for this event — {self.number_of_tickets} '
                'ticket(s) requested.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
