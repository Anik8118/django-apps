"""Models for the Hotel Booking Management System."""
from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse

# Bookings in these statuses count towards revenue and block the room.
REVENUE_STATUSES = ('confirmed', 'completed')
ACTIVE_STATUSES = ('confirmed', 'checked_in')


class Room(models.Model):
    """A hotel room that guests can book."""
    TYPE_CHOICES = [
        ('single', 'Single'),
        ('double', 'Double'),
        ('deluxe', 'Deluxe'),
        ('suite', 'Suite'),
        ('family', 'Family'),
    ]
    STATUS_CHOICES = [
        ('available', 'Available'),
        ('occupied', 'Occupied'),
        ('maintenance', 'Maintenance'),
    ]
    number = models.CharField(
        max_length=20, unique=True,
        help_text='Room number, e.g. 101')
    room_type = models.CharField(
        max_length=10, choices=TYPE_CHOICES, default='double')
    price_per_night = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))])
    capacity = models.PositiveIntegerField(
        default=2, validators=[MinValueValidator(1)],
        help_text='Maximum number of guests')
    status = models.CharField(
        max_length=12, choices=STATUS_CHOICES, default='available')
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['number']

    def __str__(self):
        return (f'Room {self.number} '
                f'({self.get_room_type_display()})')

    def get_absolute_url(self):
        return reverse('room_detail', args=[self.pk])

    @property
    def is_available(self):
        return self.status == 'available'

    def is_free_between(self, check_in, check_out, exclude_booking=None):
        """True when no non-cancelled booking overlaps the dates."""
        overlapping = Booking.objects.filter(
            room=self,
            check_in__lt=check_out,
            check_out__gt=check_in,
        ).exclude(status='cancelled')
        if exclude_booking is not None:
            overlapping = overlapping.exclude(pk=exclude_booking.pk)
        return not overlapping.exists()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Guest(models.Model):
    """A hotel guest who makes bookings."""
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    email = models.EmailField(unique=True)
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return f'{self.first_name} {self.last_name}'

    def get_absolute_url(self):
        return reverse('guest_detail', args=[self.pk])

    @property
    def booking_count(self):
        return self.bookings.count()

    @property
    def total_spent(self):
        """Total of all non-cancelled bookings made by this guest."""
        total = Decimal('0.00')
        for booking in self.bookings.exclude(status='cancelled'):
            total += booking.total_bill
        return total

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Booking(models.Model):
    """A room booking for a guest over a range of dates."""
    STATUS_CHOICES = [
        ('confirmed', 'Confirmed'),
        ('checked_in', 'Checked In'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    guest = models.ForeignKey(
        Guest, on_delete=models.PROTECT, related_name='bookings')
    room = models.ForeignKey(
        Room, on_delete=models.PROTECT, related_name='bookings')
    check_in = models.DateField()
    check_out = models.DateField()
    status = models.CharField(
        max_length=11, choices=STATUS_CHOICES, default='confirmed')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-check_in']

    def __str__(self):
        return (f'Booking #{self.pk} — {self.guest} in {self.room} '
                f'({self.check_in} to {self.check_out})')

    def get_absolute_url(self):
        return reverse('booking_detail', args=[self.pk])

    @property
    def nights(self):
        """Number of nights: check-out minus check-in."""
        return (self.check_out - self.check_in).days

    @property
    def total_bill(self):
        """Nights multiplied by the room's price per night."""
        return self.nights * self.room.price_per_night

    @property
    def is_active(self):
        return self.status in ACTIVE_STATUSES

    @property
    def can_check_in(self):
        return self.status == 'confirmed'

    @property
    def can_complete(self):
        return self.status == 'checked_in'

    @property
    def can_cancel(self):
        return self.status in ACTIVE_STATUSES

    def clean(self):
        # Check-in cannot be in the past.
        if self.check_in and self.check_in < date.today():
            raise ValidationError(
                {'check_in': 'Check-in date cannot be in the past.'})
        # Check-out must be after check-in.
        if self.check_in and self.check_out:
            if self.check_out <= self.check_in:
                raise ValidationError(
                    {'check_out': 'Check-out date must be after '
                     'the check-in date.'})
        # No overlapping booking for the same room (cancelled
        # bookings do not block the room).
        if (self.room_id and self.check_in and self.check_out
                and self.status != 'cancelled'):
            overlapping = Booking.objects.filter(
                room_id=self.room_id,
                check_in__lt=self.check_out,
                check_out__gt=self.check_in,
            ).exclude(status='cancelled')
            if self.pk:
                overlapping = overlapping.exclude(pk=self.pk)
            if overlapping.exists():
                clash = overlapping.first()
                raise ValidationError(
                    f'Room {self.room.number} is already booked from '
                    f'{clash.check_in} to {clash.check_out}.')
        # A room under maintenance cannot take new bookings.
        if (self.room_id and self.status in ACTIVE_STATUSES
                and not self.pk):
            room = Room.objects.filter(pk=self.room_id).first()
            if room is not None and room.status == 'maintenance':
                raise ValidationError(
                    {'room': f'Room {room.number} is under maintenance '
                     'and cannot be booked.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def check_in_guest(self):
        """Mark a confirmed booking as checked in and occupy the
        room."""
        if not self.can_check_in:
            raise ValidationError(
                'Only a confirmed booking can be checked in '
                f'(this booking is {self.get_status_display()}).')
        self.status = 'checked_in'
        self.save()
        self.room.status = 'occupied'
        self.room.save()

    def complete(self):
        """Mark a checked-in booking as completed and free the room."""
        if not self.can_complete:
            raise ValidationError(
                'Only a checked-in booking can be completed '
                f'(this booking is {self.get_status_display()}).')
        self.status = 'completed'
        self.save()
        self.room.status = 'available'
        self.room.save()

    def cancel(self):
        """Cancel a confirmed or checked-in booking; a cancelled
        booking no longer blocks the room, and a checked-in room is
        freed."""
        if not self.can_cancel:
            raise ValidationError(
                'Only confirmed or checked-in bookings can be '
                'cancelled '
                f'(this booking is {self.get_status_display()}).')
        was_checked_in = self.status == 'checked_in'
        self.status = 'cancelled'
        self.save()
        if was_checked_in:
            self.room.status = 'available'
            self.room.save()
