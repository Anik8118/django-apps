"""Admin for the Event Management System."""
from django.contrib import admin

from .models import Category, Event, Organizer, Registration


class EventInline(admin.TabularInline):
    model = Event
    extra = 0
    fields = ('title', 'venue', 'start_datetime', 'capacity',
              'ticket_price', 'status')
    show_change_link = True


class RegistrationInline(admin.TabularInline):
    model = Registration
    extra = 0
    fields = ('attendee_name', 'attendee_email',
              'attendee_phone', 'number_of_tickets', 'status')
    readonly_fields = ('attendee_email',)
    show_change_link = True


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'event_count', 'created_at')
    search_fields = ('name',)
    ordering = ('name',)
    inlines = [EventInline]


@admin.register(Organizer)
class OrganizerAdmin(admin.ModelAdmin):
    list_display = ('name', 'organization', 'email', 'phone',
                    'event_count', 'upcoming_event_count')
    list_filter = ('organization',)
    search_fields = ('name', 'email', 'organization')
    ordering = ('name',)
    inlines = [EventInline]


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'organizer', 'venue',
                    'start_datetime', 'end_datetime', 'capacity',
                    'tickets_sold', 'seats_available',
                    'ticket_price', 'status', 'revenue')
    list_filter = ('status', 'category', 'organizer')
    search_fields = ('title', 'description', 'venue',
                     'organizer__name')
    date_hierarchy = 'start_datetime'
    ordering = ('start_datetime',)
    inlines = [RegistrationInline]


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ('attendee_name', 'attendee_email',
                    'attendee_phone', 'event', 'number_of_tickets',
                    'total_price', 'status', 'registered_at')
    list_filter = ('status', 'event__category', 'event')
    search_fields = ('attendee_name', 'attendee_email',
                     'attendee_phone', 'event__title')
    date_hierarchy = 'registered_at'
    ordering = ('-registered_at',)
