"""Admin for the Bus Ticket Booking System."""
from django.contrib import admin

from .models import Booking, Bus, Route, Trip


class BookingInline(admin.TabularInline):
    model = Booking
    extra = 0
    fields = ('passenger_name', 'passenger_phone', 'seat_number',
              'booking_status', 'payment_status', 'fare')
    readonly_fields = ('fare',)


@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    list_display = ('origin', 'destination', 'distance_km',
                    'duration_minutes', 'fare', 'trip_count')
    search_fields = ('origin', 'destination')
    ordering = ('origin', 'destination')


@admin.register(Bus)
class BusAdmin(admin.ModelAdmin):
    list_display = ('operator', 'coach_type',
                    'registration_number', 'total_seats',
                    'trip_count')
    list_filter = ('coach_type', 'operator')
    search_fields = ('operator', 'registration_number')
    ordering = ('operator', 'registration_number')


@admin.register(Trip)
class TripAdmin(admin.ModelAdmin):
    list_display = ('route', 'bus', 'departure_datetime',
                    'arrival_datetime', 'status', 'seats_booked',
                    'available_seats', 'total_revenue')
    list_filter = ('status', 'route', 'bus')
    search_fields = ('route__origin', 'route__destination',
                     'bus__operator', 'bus__registration_number')
    date_hierarchy = 'departure_datetime'
    ordering = ('departure_datetime',)
    inlines = [BookingInline]


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('passenger_name', 'passenger_phone', 'trip',
                    'seat_number', 'booking_status',
                    'payment_status', 'fare', 'created_at')
    list_filter = ('booking_status', 'payment_status',
                   'trip__route')
    search_fields = ('passenger_name', 'passenger_phone',
                     'trip__route__origin',
                     'trip__route__destination')
    date_hierarchy = 'created_at'
    ordering = ('-created_at',)
