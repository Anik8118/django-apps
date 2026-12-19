"""Forms for the Hotel Booking Management System."""
from django import forms

from .models import Booking, Guest, Room


class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = ['number', 'room_type', 'price_per_night', 'capacity',
                  'status', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class GuestForm(forms.ModelForm):
    class Meta:
        model = Guest
        fields = ['first_name', 'last_name', 'phone', 'email', 'address']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
        }


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['guest', 'room', 'check_in', 'check_out', 'status',
                  'notes']
        widgets = {
            'check_in': forms.DateInput(attrs={'type': 'date'}),
            'check_out': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Rooms under maintenance cannot be picked for a new booking.
        if self.instance.pk is None:
            self.fields['room'].queryset = Room.objects.exclude(
                status='maintenance').order_by('number')
