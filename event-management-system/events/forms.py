"""Forms for the Event Management System."""
from django import forms

from .models import Category, Event, Organizer, Registration


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'description']


class OrganizerForm(forms.ModelForm):
    class Meta:
        model = Organizer
        fields = ['name', 'email', 'phone', 'organization']


class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ['title', 'description', 'category', 'organizer',
                  'venue', 'start_datetime', 'end_datetime',
                  'capacity', 'ticket_price', 'status']
        widgets = {
            'start_datetime': forms.DateTimeInput(
                attrs={'type': 'datetime-local'}),
            'end_datetime': forms.DateTimeInput(
                attrs={'type': 'datetime-local'}),
            'description': forms.Textarea(attrs={'rows': 4}),
        }


class RegistrationForm(forms.ModelForm):
    class Meta:
        model = Registration
        fields = ['event', 'attendee_name', 'attendee_email',
                  'attendee_phone', 'number_of_tickets', 'status']

    def __init__(self, *args, event=None, **kwargs):
        super().__init__(*args, **kwargs)
        if event is not None:
            self.fields['event'].initial = event
            self.fields['event'].queryset = Event.objects.filter(
                pk=event.pk)
