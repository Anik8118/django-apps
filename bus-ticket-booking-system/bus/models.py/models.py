"""Models for the Bus Ticket Booking System."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Sum
from django.urls import reverse
from django.utils import timezone


class Route(models.Model):
    """A bus route between two places, with its fare."""
    origin = models.CharField(
        max_length=100, help_text='Starting place, e.g. Dhaka')
    destination = models.CharField(
        max_length=100, help_text='Ending place, e.g. Chittagong')
    distance_km = models.PositiveIntegerField(
        blank=True, null=True,
        help_text='Distance in kilometres (optional)')
    duration_minutes = models.PositiveIntegerField(
        blank=True, null=True,
        help_text='Typical journey time in minutes (optional)')
    fare = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Ticket fare per seat in BDT')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['origin', 'destination']
        unique_together = ('origin', 'destination')

    def __str__(self):
        return f'{self.origin} → {self.destination}'

    def get_absolute_url(self):
        return reverse('route_detail', args=[self.pk])

    @property
    def trip_count(self):
        return self.trips.count()

    def clean(self):
        if self.origin and self.destination \
                and self.origin.strip().lower() \
                == self.destination.strip().lower():
            raise ValidationError(
                'Origin and destination cannot be the same place.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Bus(models.Model):
    """A bus run by an operator, with a fixed number of seats."""
    COACH_TYPE_CHOICES = [
        ('ac', 'AC Coach'),
        ('non_ac', 'Non-AC Coach'),
        ('sleeper', 'Sleeper Coach'),
        ('luxury', 'Luxury Coach'),
    ]
    operator = models.CharField(
        max_length=100, help_text='e.g. Green Line, Shohag Paribahan')
    coach_type = models.CharField(
        max_length=20, choices=COACH_TYPE_CHOICES, default='ac')
    registration_number = models.CharField(
        max_length=30, unique=True,
        help_text='e.g. DHAKA METRO-B 12-3456')
    total_seats = models.PositiveIntegerField(
        default=40, validators=[MinValueValidator(1)],
        help_text='Total seats on the bus')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['operator', 'registration_number']
        verbose_name_plural = 'buses'

    def __str__(self):
        return (f'{self.operator} — {self.registration_number} '
                f'({self.get_coach_type_display()})')

    def get_absolute_url(self):
        return reverse('bus_detail', args=[self.pk])

    @property
    def trip_count(self):
        return self.trips.count()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Trip(models.Model):
    """One scheduled run of a bus on a route."""
    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    route = models.ForeignKey(
        Route, on_delete=models.PROTECT, related_name='trips')
    bus = models.ForeignKey(
        Bus, on_delete=models.PROTECT, related_name='trips')
    departure_datetime = models.DateTimeField(
        help_text='When the bus leaves')
    arrival_datetime = models.DateTimeField(
        help_text='When the bus is expected to arrive')
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='scheduled')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['departure_datetime']

    def __str__(self):
        return (f'{self.route} — '
                f'{self.departure_datetime.strftime("%d %b %Y, %I:%M %p")} '
                f'({self.bus.operator})')

    def get_absolute_url(self):
        return reverse('trip_detail', args=[self.pk])

    @property
    def seats_booked(self):
        """Seats taken by confirmed bookings."""
        return self.bookings.filter(
            booking_status='confirmed').count()

    @property
    def available_seats(self):
        """Seats still free on this trip."""
        return max(self.bus.total_seats - self.seats_booked, 0)

    @property
    def is_full(self):
        return self.available_seats == 0

    @property
    def is_past(self):
        return self.departure_datetime < timezone.now()

    @property
    def is_bookable(self):
        return (self.status == 'scheduled' and not self.is_past
                and not self.is_full)

    @property
    def total_revenue(self):
        """Fare collected from paid, confirmed bookings."""
        total = self.bookings.filter(
            booking_status='confirmed',
            payment_status='paid').aggregate(
            total=Sum('fare'))['total']
        return total or Decimal('0.00')

    def clean(self):
        if self.departure_datetime and self.arrival_datetime \
                and self.arrival_datetime <= self.departure_datetime:
            raise ValidationError(
                'Arrival time must be after the departure time.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Booking(models.Model):
    """One passenger's ticket for one seat on one trip.

    The fare is always taken from the trip's route, never typed
    in by hand.
    """
    BOOKING_STATUS_CHOICES = [
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
    ]
    PAYMENT_STATUS_CHOICES = [
        ('unpaid', 'Unpaid'),
        ('paid', 'Paid'),
        ('refunded', 'Refunded'),
    ]
    trip = models.ForeignKey(
        Trip, on_delete=models.CASCADE, related_name='bookings')
    passenger_name = models.CharField(max_length=150)
    passenger_phone = models.CharField(max_length=20)
    seat_number = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        help_text='Seat number on the bus, e.g. A1 is seat 1')
    booking_status = models.CharField(
        max_length=20, choices=BOOKING_STATUS_CHOICES,
        default='confirmed')
    payment_status = models.CharField(
        max_length=20, choices=PAYMENT_STATUS_CHOICES,
        default='unpaid')
    fare = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal('0.00'),
        help_text='Fare in BDT — set automatically from the route')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return (f'{self.passenger_name} — Seat {self.seat_number} '
                f'on {self.trip.route} '
                f'({self.get_booking_status_display()})')

    def get_absolute_url(self):
        return reverse('booking_detail', args=[self.pk])

    def clean(self):
        if not self.trip_id:
            return
        trip = self.trip
        # The seat number must exist on this bus.
        if self.seat_number is not None:
            if self.seat_number < 1 \
                    or self.seat_number > trip.bus.total_seats:
                raise ValidationError(
                    f'Seat {self.seat_number} does not exist on '
                    f'this bus — it has {trip.bus.total_seats} '
                    'seats (1 to '
                    f'{trip.bus.total_seats}).')
        if self.booking_status != 'confirmed':
            # A cancelled booking frees its seat, so none of the
            # seat rules below apply to it.
            return
        # A refund only makes sense for a cancelled booking.
        if self.payment_status == 'refunded':
            raise ValidationError(
                'A confirmed booking cannot be marked refunded — '
                'cancel it first.')
        # A seat already taken by another confirmed booking on
        # the same trip cannot be booked again.
        taken = Booking.objects.filter(
            trip=self.trip, seat_number=self.seat_number,
            booking_status='confirmed')
        if self.pk:
            taken = taken.exclude(pk=self.pk)
        if taken.exists():
            raise ValidationError(
                f'Seat {self.seat_number} is already booked on '
                'this trip.')
        # No more seats than the bus has.
        others = Booking.objects.filter(
            trip=self.trip, booking_status='confirmed')
        if self.pk:
            others = others.exclude(pk=self.pk)
        if others.count() >= trip.bus.total_seats:
            raise ValidationError(
                'This trip is fully booked — no seats are left.')
        # A trip that already left cannot take a new booking.
        if self._state.adding and trip.is_past:
            raise ValidationError(
                'This trip has already departed — it cannot be '
                'booked.')

    def save(self, *args, **kwargs):
        # The fare always comes from the trip's route.
        if self.trip_id:
            self.fare = self.trip.route.fare
        self.full_clean()
        super().save(*args, **kwargs)
