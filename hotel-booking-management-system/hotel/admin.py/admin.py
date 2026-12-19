"""Admin for the Hotel Booking Management System."""
from django.contrib import admin

from .models import Booking, Guest, Room


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ('number', 'room_type', 'price_per_night',
                    'capacity', 'status')
    list_filter = ('room_type', 'status')
    search_fields = ('number', 'description')
    ordering = ('number',)


class BookingInline(admin.TabularInline):
    model = Booking
    extra = 0
    fields = ('room', 'check_in', 'check_out', 'status')
    readonly_fields = ('room', 'check_in', 'check_out', 'status')
    can_delete = False


@admin.register(Guest)
class GuestAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'phone', 'email',
                    'booking_count')
    search_fields = ('first_name', 'last_name', 'email', 'phone')
    ordering = ('last_name', 'first_name')
    inlines = [BookingInline]




@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'guest', 'room', 'check_in', 'check_out',
                    'nights', 'total_bill', 'status')
    list_filter = ('status', 'room__room_type', 'check_in')
    search_fields = ('guest__first_name', 'guest__last_name',
                     'room__number')
    date_hierarchy = 'check_in'
    ordering = ('-check_in',)
