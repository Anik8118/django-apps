"""Views for the Hotel Booking Management System."""
from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render

from .forms import BookingForm, GuestForm, RoomForm
from .models import ACTIVE_STATUSES, REVENUE_STATUSES, Booking, Guest, Room


def dashboard(request):
    """Home page: room counts, today's arrivals and departures,
    revenue and recent bookings."""
    today = date.today()
    revenue_bookings = Booking.objects.filter(
        status__in=REVENUE_STATUSES).select_related('room')
    revenue = sum(
        (booking.total_bill for booking in revenue_bookings),
        Decimal('0.00'))
    context = {
        'total_rooms': Room.objects.count(),
        'available_rooms': Room.objects.filter(
            status='available').count(),
        'occupied_rooms': Room.objects.filter(
            status='occupied').count(),
        'maintenance_rooms': Room.objects.filter(
            status='maintenance').count(),
        'total_guests': Guest.objects.count(),
        'total_bookings': Booking.objects.count(),
        'active_bookings': Booking.objects.filter(
            status__in=ACTIVE_STATUSES).count(),
        'today_checkins': Booking.objects.filter(
            check_in=today).exclude(status='cancelled').count(),
        'today_checkouts': Booking.objects.filter(
            check_out=today).exclude(status='cancelled').count(),
        'revenue': revenue,
        'todays_arrivals': Booking.objects.filter(
            check_in=today).exclude(
            status='cancelled').select_related('guest', 'room'),
        'todays_departures': Booking.objects.filter(
            check_out=today).exclude(
            status='cancelled').select_related('guest', 'room'),
        'recent_bookings': Booking.objects.select_related(
            'guest', 'room').order_by('-created_at')[:10],
        'rooms_by_type': Room.objects.values(
            'room_type').order_by('room_type'),
    }
    return render(request, 'hotel/dashboard.html', context)


# ---- Rooms -------------------------------------------------------

def room_list(request):
    """All rooms: search by number, filter by type or status."""
    query = request.GET.get('q', '').strip()
    room_type = request.GET.get('type', '')
    status = request.GET.get('status', '')
    rooms = Room.objects.all()
    if query:
        rooms = rooms.filter(number__icontains=query)
    if room_type in dict(Room.TYPE_CHOICES):
        rooms = rooms.filter(room_type=room_type)
    if status in dict(Room.STATUS_CHOICES):
        rooms = rooms.filter(status=status)
    context = {
        'rooms': rooms,
        'query': query,
        'type_choices': Room.TYPE_CHOICES,
        'status_choices': Room.STATUS_CHOICES,
        'selected_type': room_type,
        'selected_status': status,
    }
    return render(request, 'hotel/room_list.html', context)


def room_detail(request, pk):
    room = get_object_or_404(Room, pk=pk)
    bookings = room.bookings.select_related('guest').order_by(
        '-check_in')[:10]
    return render(request, 'hotel/room_detail.html',
                  {'room': room, 'bookings': bookings})


def room_create(request):
    form = RoomForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        room = form.save()
        messages.success(request, f'Room {room.number} added.')
        return redirect(room)
    return render(request, 'hotel/room_form.html',
                  {'form': form, 'title': 'Add Room'})


def room_update(request, pk):
    room = get_object_or_404(Room, pk=pk)
    form = RoomForm(request.POST or None, instance=room)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Room {room.number} updated.')
        return redirect(room)
    return render(request, 'hotel/room_form.html',
                  {'form': form, 'title': f'Edit Room {room.number}'})


def room_delete(request, pk):
    room = get_object_or_404(Room, pk=pk)
    if request.method == 'POST':
        number = room.number
        try:
            room.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete Room {number}: it has bookings on '
                'record.')
            return redirect('room_list')
        messages.success(request, f'Room {number} deleted.')
        return redirect('room_list')
    return render(request, 'hotel/room_confirm_delete.html',
                  {'room': room})


# ---- Guests ------------------------------------------------------

def guest_list(request):
    """All guests: search by name, email or phone."""
    query = request.GET.get('q', '').strip()
    guests = Guest.objects.all()
    if query:
        guests = guests.filter(
            Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(email__icontains=query)
            | Q(phone__icontains=query))
    return render(request, 'hotel/guest_list.html',
                  {'guests': guests, 'query': query})


def guest_detail(request, pk):
    guest = get_object_or_404(Guest, pk=pk)
    bookings = guest.bookings.select_related('room').order_by(
        '-check_in')
    return render(request, 'hotel/guest_detail.html',
                  {'guest': guest, 'bookings': bookings})


def guest_create(request):
    form = GuestForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        guest = form.save()
        messages.success(request, f'Guest {guest} registered.')
        return redirect(guest)
    return render(request, 'hotel/guest_form.html',
                  {'form': form, 'title': 'Register Guest'})


def guest_update(request, pk):
    guest = get_object_or_404(Guest, pk=pk)
    form = GuestForm(request.POST or None, instance=guest)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Guest {guest} updated.')
        return redirect(guest)
    return render(request, 'hotel/guest_form.html',
                  {'form': form, 'title': f'Edit {guest}'})


def guest_delete(request, pk):
    guest = get_object_or_404(Guest, pk=pk)
    if request.method == 'POST':
        name = str(guest)
        try:
            guest.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete {name}: they have bookings on record.')
            return redirect('guest_list')
        messages.success(request, f'Guest {name} deleted.')
        return redirect('guest_list')
    return render(request, 'hotel/guest_confirm_delete.html',
                  {'guest': guest})


# ---- Bookings ----------------------------------------------------

def booking_list(request):
    """All bookings: filter by status, guest, room or date."""
    status = request.GET.get('status', '')
    guest_id = request.GET.get('guest', '')
    room_id = request.GET.get('room', '')
    date_filter = request.GET.get('date', '')
    bookings = Booking.objects.select_related('guest', 'room')
    if status in dict(Booking.STATUS_CHOICES):
        bookings = bookings.filter(status=status)
    if guest_id:
        bookings = bookings.filter(guest_id=guest_id)
    if room_id:
        bookings = bookings.filter(room_id=room_id)
    if date_filter:
        bookings = bookings.filter(check_in=date_filter)
    context = {
        'bookings': bookings,
        'status_choices': Booking.STATUS_CHOICES,
        'status_filter': status,
        'guests': Guest.objects.all(),
        'selected_guest': guest_id,
        'rooms': Room.objects.all(),
        'selected_room': room_id,
        'date_filter': date_filter,
    }
    return render(request, 'hotel/booking_list.html', context)


def booking_detail(request, pk):
    booking = get_object_or_404(
        Booking.objects.select_related('guest', 'room'), pk=pk)
    return render(request, 'hotel/booking_detail.html',
                  {'booking': booking})


def booking_create(request):
    form = BookingForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        booking = form.save()
        messages.success(
            request,
            f'Booking #{booking.pk} created for {booking.guest} — '
            f'{booking.nights} night(s), total ৳{booking.total_bill}.')
        return redirect(booking)
    return render(request, 'hotel/booking_form.html',
                  {'form': form, 'title': 'New Booking'})


def booking_update(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    form = BookingForm(request.POST or None, instance=booking)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Booking #{booking.pk} updated.')
        return redirect(booking)
    return render(request, 'hotel/booking_form.html',
                  {'form': form,
                   'title': f'Edit Booking #{booking.pk}'})


def booking_delete(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    if request.method == 'POST':
        booking.delete()
        messages.success(request, f'Booking #{pk} deleted.')
        return redirect('booking_list')
    return render(request, 'hotel/booking_confirm_delete.html',
                  {'booking': booking})


def booking_check_in(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    if request.method == 'POST':
        try:
            booking.check_in_guest()
        except ValidationError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(
                request,
                f'{booking.guest} checked in to Room '
                f'{booking.room.number}.')
    return redirect(booking)


def booking_complete(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    if request.method == 'POST':
        try:
            booking.complete()
        except ValidationError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(
                request,
                f'Booking #{booking.pk} completed — total bill '
                f'৳{booking.total_bill}. Room {booking.room.number} '
                'is available again.')
    return redirect(booking)


def booking_cancel(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    if request.method == 'POST':
        try:
            booking.cancel()
        except ValidationError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(
                request,
                f'Booking #{booking.pk} cancelled. Room '
                f'{booking.room.number} is free for those dates again.')
    return redirect(booking)
