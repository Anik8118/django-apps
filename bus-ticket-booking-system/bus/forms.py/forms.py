"""Forms for the Bus Ticket Booking System."""
from django import forms

from .models import Booking, Bus, Route, Trip


class RouteForm(forms.ModelForm):
    class Meta:
        model = Route
        fields = ['origin', 'destination', 'distance_km',
                  'duration_minutes', 'fare']


class BusForm(forms.ModelForm):
    class Meta:
        model = Bus
        fields = ['operator', 'coach_type', 'registration_number',
                  'total_seats']


class TripForm(forms.ModelForm):
    class Meta:
        model = Trip
        fields = ['route', 'bus', 'departure_datetime',
                  'arrival_datetime', 'status']
        widgets = {
            'departure_datetime': forms.DateTimeInput(
                attrs={'type': 'datetime-local'}),
            'arrival_datetime': forms.DateTimeInput(
                attrs={'type': 'datetime-local'}),
        }


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        # The fare is set automatically from the trip's route,
        # so it is never part of the form.
        fields = ['trip', 'passenger_name', 'passenger_phone',
                  'seat_number', 'booking_status', 'payment_status']

    def __init__(self, *args, trip=None, **kwargs):
        super().__init__(*args, **kwargs)
        if trip is not None:
            self.fields['trip'].initial = trip
