"""Views for the Bus Ticket Booking System."""
from decimal import Decimal

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Q, Sum
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import BookingForm, BusForm, RouteForm, TripForm
from .models import Booking, Bus, Route, Trip


def dashboard(request):
    """Home page: totals, today's bookings and revenue."""
    today = timezone.localdate()
    bookings = Booking.objects.select_related(
        'trip', 'trip__route', 'trip__bus')
    todays_bookings = bookings.filter(created_at__date=today)
    paid = bookings.filter(
        booking_status='confirmed', payment_status='paid')
    revenue = paid.aggregate(
        total=Sum('fare'))['total'] or Decimal('0.00')
    todays_revenue = todays_bookings.filter(
        booking_status='confirmed',
        payment_status='paid').aggregate(
        total=Sum('fare'))['total'] or Decimal('0.00')
    context = {
        'total_routes': Route.objects.count(),
        'total_buses': Bus.objects.count(),
        'total_trips': Trip.objects.count(),
        'total_bookings': bookings.count(),
        'todays_bookings': todays_bookings.count(),
        'todays_confirmed': todays_bookings.filter(
            booking_status='confirmed').count(),
        'todays_cancelled': todays_bookings.filter(
            booking_status='cancelled').count(),
        'total_revenue': revenue,
        'todays_revenue': todays_revenue,
        'unpaid_count': bookings.filter(
            booking_status='confirmed',
            payment_status='unpaid').count(),
        'upcoming_trips': Trip.objects.select_related(
            'route', 'bus').filter(
            departure_datetime__gte=timezone.now(),
            status='scheduled').order_by(
            'departure_datetime')[:5],
        'recent_bookings': bookings.order_by('-created_at')[:5],
        'today': today,
    }
    return render(request, 'bus/dashboard.html', context)


# ---- Routes ------------------------------------------------------

def route_list(request):
    query = request.GET.get('q', '').strip()
    routes = Route.objects.all()
    if query:
        routes = routes.filter(
            Q(origin__icontains=query)
            | Q(destination__icontains=query))
    return render(request, 'bus/route_list.html',
                  {'routes': routes, 'query': query})


def route_detail(request, pk):
    route = get_object_or_404(Route, pk=pk)
    trips = route.trips.select_related('bus').order_by(
        'departure_datetime')
    return render(request, 'bus/route_detail.html',
                  {'route': route, 'trips': trips})


def route_create(request):
    form = RouteForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        route = form.save()
        messages.success(request, f'Route "{route}" added.')
        return redirect(route)
    return render(request, 'bus/route_form.html',
                  {'form': form, 'title': 'Add Route'})


def route_update(request, pk):
    route = get_object_or_404(Route, pk=pk)
    form = RouteForm(request.POST or None, instance=route)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Route "{route}" updated.')
        return redirect(route)
    return render(request, 'bus/route_form.html',
                  {'form': form,
                   'title': f'Edit Route "{route}"'})


def route_delete(request, pk):
    route = get_object_or_404(Route, pk=pk)
    if request.method == 'POST':
        name = str(route)
        try:
            route.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}": it still has trips.')
            return redirect('route_list')
        messages.success(request, f'Route "{name}" deleted.')
        return redirect('route_list')
    return render(request, 'bus/route_confirm_delete.html',
                  {'route': route})


# ---- Buses -------------------------------------------------------

def bus_list(request):
    query = request.GET.get('q', '').strip()
    coach_type = request.GET.get('type', '')
    buses = Bus.objects.all()
    if query:
        buses = buses.filter(
            Q(operator__icontains=query)
            | Q(registration_number__icontains=query))
    if coach_type in dict(Bus.COACH_TYPE_CHOICES):
        buses = buses.filter(coach_type=coach_type)
    context = {
        'buses': buses,
        'query': query,
        'coach_type_choices': Bus.COACH_TYPE_CHOICES,
        'type_filter': coach_type,
    }
    return render(request, 'bus/bus_list.html', context)


def bus_detail(request, pk):
    bus = get_object_or_404(Bus, pk=pk)
    trips = bus.trips.select_related('route').order_by(
        'departure_datetime')
    return render(request, 'bus/bus_detail.html',
                  {'bus': bus, 'trips': trips})


def bus_create(request):
    form = BusForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        bus = form.save()
        messages.success(request, f'Bus "{bus}" added.')
        return redirect(bus)
    return render(request, 'bus/bus_form.html',
                  {'form': form, 'title': 'Add Bus'})


def bus_update(request, pk):
    bus = get_object_or_404(Bus, pk=pk)
    form = BusForm(request.POST or None, instance=bus)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Bus "{bus}" updated.')
        return redirect(bus)
    return render(request, 'bus/bus_form.html',
                  {'form': form, 'title': f'Edit Bus "{bus}"'})


def bus_delete(request, pk):
    bus = get_object_or_404(Bus, pk=pk)
    if request.method == 'POST':
        name = str(bus)
        try:
            bus.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}": it still has trips.')
            return redirect('bus_list')
        messages.success(request, f'Bus "{name}" deleted.')
        return redirect('bus_list')
    return render(request, 'bus/bus_confirm_delete.html',
                  {'bus': bus})


# ---- Trips -------------------------------------------------------

def trip_list(request):
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    trips = Trip.objects.select_related('route', 'bus')
    if query:
        trips = trips.filter(
            Q(route__origin__icontains=query)
            | Q(route__destination__icontains=query)
            | Q(bus__operator__icontains=query))
    if status in dict(Trip.STATUS_CHOICES):
        trips = trips.filter(status=status)
    context = {
        'trips': trips,
        'query': query,
        'status_choices': Trip.STATUS_CHOICES,
        'status_filter': status,
    }
    return render(request, 'bus/trip_list.html', context)


def trip_detail(request, pk):
    trip = get_object_or_404(
        Trip.objects.select_related('route', 'bus'), pk=pk)
    bookings = trip.bookings.order_by('seat_number')
    return render(request, 'bus/trip_detail.html',
                  {'trip': trip, 'bookings': bookings})


def trip_create(request):
    form = TripForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        trip = form.save()
        messages.success(request, f'Trip "{trip}" added.')
        return redirect(trip)
    return render(request, 'bus/trip_form.html',
                  {'form': form, 'title': 'Add Trip'})


def trip_update(request, pk):
    trip = get_object_or_404(Trip, pk=pk)
    form = TripForm(request.POST or None, instance=trip)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Trip "{trip}" updated.')
        return redirect(trip)
    return render(request, 'bus/trip_form.html',
                  {'form': form, 'title': f'Edit Trip "{trip}"'})


def trip_delete(request, pk):
    trip = get_object_or_404(Trip, pk=pk)
    if request.method == 'POST':
        name = str(trip)
        trip.delete()
        messages.success(request, f'Trip "{name}" deleted.')
        return redirect('trip_list')
    return render(request, 'bus/trip_confirm_delete.html',
                  {'trip': trip})


# ---- Bookings ----------------------------------------------------

def booking_list(request):
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    payment = request.GET.get('payment', '')
    trip_id = request.GET.get('trip', '')
    bookings = Booking.objects.select_related(
        'trip', 'trip__route', 'trip__bus')
    if query:
        bookings = bookings.filter(
            Q(passenger_name__icontains=query)
            | Q(passenger_phone__icontains=query))
    if status in dict(Booking.BOOKING_STATUS_CHOICES):
        bookings = bookings.filter(booking_status=status)
    if payment in dict(Booking.PAYMENT_STATUS_CHOICES):
        bookings = bookings.filter(payment_status=payment)
    if trip_id:
        bookings = bookings.filter(trip_id=trip_id)
    context = {
        'bookings': bookings,
        'query': query,
        'status_choices': Booking.BOOKING_STATUS_CHOICES,
        'status_filter': status,
        'payment_choices': Booking.PAYMENT_STATUS_CHOICES,
        'payment_filter': payment,
        'trips': Trip.objects.select_related('route', 'bus'),
        'selected_trip': trip_id,
    }
    return render(request, 'bus/booking_list.html', context)


def booking_detail(request, pk):
    booking = get_object_or_404(
        Booking.objects.select_related(
            'trip', 'trip__route', 'trip__bus'), pk=pk)
    return render(request, 'bus/booking_detail.html',
                  {'booking': booking})


def booking_create(request):
    trip = None
    trip_id = request.GET.get('trip', '')
    if trip_id:
        trip = get_object_or_404(Trip, pk=trip_id)
    form = BookingForm(request.POST or None, trip=trip)
    if request.method == 'POST' and form.is_valid():
        try:
            booking = form.save()
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            messages.success(
                request,
                f'Ticket booked: {booking.passenger_name} — '
                f'Seat {booking.seat_number} on '
                f'{booking.trip.route} for ৳{booking.fare}.')
            return redirect(booking)
    return render(request, 'bus/booking_form.html',
                  {'form': form, 'title': 'Book a Ticket',
                   'trip': trip})


def booking_update(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    form = BookingForm(request.POST or None, instance=booking)
    if request.method == 'POST' and form.is_valid():
        try:
            form.save()
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            messages.success(request, 'Booking updated.')
            return redirect(booking)
    return render(request, 'bus/booking_form.html',
                  {'form': form,
                   'title': f'Edit Booking — {booking.passenger_name}',
                   'trip': booking.trip})


def booking_delete(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    if request.method == 'POST':
        name = str(booking)
        booking.delete()
        messages.success(request, f'Booking "{name}" deleted.')
        return redirect('booking_list')
    return render(request, 'bus/booking_confirm_delete.html',
                  {'booking': booking})
