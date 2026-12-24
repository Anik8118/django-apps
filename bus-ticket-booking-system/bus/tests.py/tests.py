"""Tests for the Bus Ticket Booking System."""
from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Booking, Bus, Route, Trip


def make_route(origin='Dhaka', destination='Chittagong',
               fare=Decimal('1200.00')):
    route, _ = Route.objects.get_or_create(
        origin=origin, destination=destination,
        defaults={'distance_km': 250, 'duration_minutes': 360,
                  'fare': fare})
    return route


def make_bus(operator='Green Line', total_seats=40,
             registration='DHAKA METRO-B 12-3456'):
    bus, _ = Bus.objects.get_or_create(
        registration_number=registration,
        defaults={'operator': operator, 'coach_type': 'ac',
                  'total_seats': total_seats})
    return bus


def make_trip(route=None, bus=None, days_ahead=2):
    departure = timezone.now() + timedelta(days=days_ahead)
    return Trip.objects.create(
        route=route or make_route(),
        bus=bus or make_bus(),
        departure_datetime=departure,
        arrival_datetime=departure + timedelta(hours=6))


def make_booking(trip=None, seat_number=1, name='Karim Hasan',
                 phone='01711111111', payment_status='unpaid'):
    return Booking.objects.create(
        trip=trip or make_trip(), passenger_name=name,
        passenger_phone=phone, seat_number=seat_number,
        payment_status=payment_status)


class RouteTests(TestCase):
    def test_route_str(self):
        self.assertEqual(str(make_route()), 'Dhaka → Chittagong')

    def test_same_origin_destination_blocked(self):
        with self.assertRaises(ValidationError):
            Route.objects.create(
                origin='Dhaka', destination='dhaka',
                fare=Decimal('500.00'))

    def test_duplicate_route_blocked(self):
        make_route()
        with self.assertRaises(ValidationError):
            Route.objects.create(
                origin='Dhaka', destination='Chittagong',
                fare=Decimal('900.00'))

    def test_negative_fare_blocked(self):
        with self.assertRaises(ValidationError):
            Route.objects.create(
                origin='Dhaka', destination='Sylhet',
                fare=Decimal('-100.00'))

    def test_route_trip_count(self):
        route = make_route()
        self.assertEqual(route.trip_count, 0)
        make_trip(route=route)
        self.assertEqual(route.trip_count, 1)


class BusTests(TestCase):
    def test_bus_str(self):
        self.assertEqual(
            str(make_bus()),
            'Green Line — DHAKA METRO-B 12-3456 (AC Coach)')

    def test_zero_seats_blocked(self):
        with self.assertRaises(ValidationError):
            Bus.objects.create(
                operator='Shohag', coach_type='non_ac',
                registration_number='DHAKA METRO-B 99-9999',
                total_seats=0)

    def test_registration_number_unique(self):
        make_bus()
        with self.assertRaises(ValidationError):
            Bus.objects.create(
                operator='Shohag', coach_type='ac',
                registration_number='DHAKA METRO-B 12-3456',
                total_seats=30)


class TripTests(TestCase):
    def test_arrival_before_departure_blocked(self):
        departure = timezone.now() + timedelta(days=1)
        with self.assertRaises(ValidationError):
            Trip.objects.create(
                route=make_route(), bus=make_bus(),
                departure_datetime=departure,
                arrival_datetime=departure - timedelta(hours=1))

    def test_arrival_equal_departure_blocked(self):
        departure = timezone.now() + timedelta(days=1)
        with self.assertRaises(ValidationError):
            Trip.objects.create(
                route=make_route(), bus=make_bus(),
                departure_datetime=departure,
                arrival_datetime=departure)

    def test_available_seats_counts_confirmed_only(self):
        trip = make_trip(bus=make_bus(total_seats=3))
        self.assertEqual(trip.available_seats, 3)
        make_booking(trip=trip, seat_number=1)
        cancelled = make_booking(trip=trip, seat_number=2)
        cancelled.booking_status = 'cancelled'
        cancelled.save()
        trip.refresh_from_db()
        # Only the confirmed booking takes a seat.
        self.assertEqual(trip.seats_booked, 1)
        self.assertEqual(trip.available_seats, 2)
        self.assertFalse(trip.is_full)
        self.assertTrue(trip.is_bookable)

    def test_is_full_when_all_seats_taken(self):
        trip = make_trip(bus=make_bus(total_seats=2))
        make_booking(trip=trip, seat_number=1)
        make_booking(trip=trip, seat_number=2)
        trip.refresh_from_db()
        self.assertTrue(trip.is_full)
        self.assertEqual(trip.available_seats, 0)
        self.assertFalse(trip.is_bookable)

    def test_is_past(self):
        past = make_trip(days_ahead=-2)
        self.assertTrue(past.is_past)
        future = make_trip(days_ahead=2)
        self.assertFalse(future.is_past)

    def test_total_revenue_counts_paid_confirmed_only(self):
        trip = make_trip()
        make_booking(trip=trip, seat_number=1,
                     payment_status='paid')
        make_booking(trip=trip, seat_number=2,
                     payment_status='unpaid')
        cancelled = make_booking(trip=trip, seat_number=3,
                                 payment_status='paid')
        cancelled.booking_status = 'cancelled'
        cancelled.save()
        trip.refresh_from_db()
        self.assertEqual(trip.total_revenue, Decimal('1200.00'))


class BookingTests(TestCase):
    def test_fare_calculated_from_route(self):
        booking = make_booking()
        self.assertEqual(booking.fare, Decimal('1200.00'))

    def test_fare_follows_route_fare(self):
        route = make_route(fare=Decimal('850.50'))
        booking = make_booking(trip=make_trip(route=route))
        self.assertEqual(booking.fare, Decimal('850.50'))

    def test_duplicate_seat_on_same_trip_blocked(self):
        trip = make_trip()
        make_booking(trip=trip, seat_number=5)
        with self.assertRaises(ValidationError):
            Booking.objects.create(
                trip=trip, passenger_name='Rahim Uddin',
                passenger_phone='01722222222', seat_number=5)

    def test_same_seat_on_different_trip_allowed(self):
        trip1 = make_trip()
        trip2 = make_trip()
        make_booking(trip=trip1, seat_number=5)
        booking = make_booking(trip=trip2, seat_number=5)
        self.assertEqual(booking.seat_number, 5)

    def test_seat_number_above_bus_capacity_blocked(self):
        trip = make_trip(bus=make_bus(total_seats=2))
        with self.assertRaises(ValidationError):
            Booking.objects.create(
                trip=trip, passenger_name='Rahim Uddin',
                passenger_phone='01722222222', seat_number=3)

    def test_seat_number_zero_blocked(self):
        trip = make_trip()
        with self.assertRaises(ValidationError):
            Booking.objects.create(
                trip=trip, passenger_name='Rahim Uddin',
                passenger_phone='01722222222', seat_number=0)

    def test_past_departure_cannot_be_booked(self):
        trip = make_trip(days_ahead=-1)
        with self.assertRaises(ValidationError):
            Booking.objects.create(
                trip=trip, passenger_name='Rahim Uddin',
                passenger_phone='01722222222', seat_number=1)

    def test_cancelled_seat_can_be_rebooked(self):
        trip = make_trip()
        booking = make_booking(trip=trip, seat_number=7)
        booking.booking_status = 'cancelled'
        booking.save()
        rebooked = Booking.objects.create(
            trip=trip, passenger_name='Rahim Uddin',
            passenger_phone='01722222222', seat_number=7)
        self.assertEqual(rebooked.seat_number, 7)

    def test_confirmed_booking_cannot_be_refunded(self):
        trip = make_trip()
        with self.assertRaises(ValidationError):
            Booking.objects.create(
                trip=trip, passenger_name='Rahim Uddin',
                passenger_phone='01722222222', seat_number=1,
                payment_status='refunded')

    def test_cancelled_booking_can_be_refunded(self):
        booking = make_booking()
        booking.booking_status = 'cancelled'
        booking.payment_status = 'refunded'
        booking.save()
        booking.refresh_from_db()
        self.assertEqual(booking.payment_status, 'refunded')

    def test_editing_existing_booking_after_departure_allowed(self):
        # A booking made in time can still have its payment
        # status updated after the bus has left.
        trip = make_trip()
        booking = make_booking(trip=trip)
        Trip.objects.filter(pk=trip.pk).update(
            departure_datetime=timezone.now() - timedelta(hours=1))
        booking.payment_status = 'paid'
        booking.save()
        booking.refresh_from_db()
        self.assertEqual(booking.payment_status, 'paid')

    def test_booking_str(self):
        booking = make_booking()
        self.assertIn('Karim Hasan', str(booking))
        self.assertIn('Seat 1', str(booking))


class ViewTests(TestCase):
    def setUp(self):
        self.trip = make_trip()
        self.booking = make_booking(
            trip=self.trip, payment_status='paid')

    def test_dashboard_returns_200(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_trips'], 1)
        self.assertEqual(response.context['total_bookings'], 1)
        self.assertEqual(response.context['todays_bookings'], 1)
        self.assertEqual(response.context['total_revenue'],
                         Decimal('1200.00'))

    def test_all_list_pages_return_200(self):
        for name in ('route_list', 'bus_list', 'trip_list',
                     'booking_list'):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200, name)

    def test_all_detail_pages_return_200(self):
        route = self.trip.route
        bus = self.trip.bus
        for name, pk in (
                ('route_detail', route.pk),
                ('bus_detail', bus.pk),
                ('trip_detail', self.trip.pk),
                ('booking_detail', self.booking.pk)):
            response = self.client.get(reverse(name, args=[pk]))
            self.assertEqual(response.status_code, 200, name)

    def test_all_form_pages_return_200(self):
        for name in ('route_create', 'bus_create', 'trip_create',
                     'booking_create'):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200, name)
        for name, pk in (
                ('route_update', self.trip.route.pk),
                ('bus_update', self.trip.bus.pk),
                ('trip_update', self.trip.pk),
                ('booking_update', self.booking.pk)):
            response = self.client.get(reverse(name, args=[pk]))
            self.assertEqual(response.status_code, 200, name)

    def test_booking_create_post_books_ticket(self):
        response = self.client.post(reverse('booking_create'), {
            'trip': self.trip.pk,
            'passenger_name': 'Rahim Uddin',
            'passenger_phone': '01733333333',
            'seat_number': 2,
            'booking_status': 'confirmed',
            'payment_status': 'paid',
        })
        self.assertEqual(response.status_code, 302)
        booking = Booking.objects.get(passenger_name='Rahim Uddin')
        self.assertEqual(booking.fare, Decimal('1200.00'))
        self.assertEqual(booking.seat_number, 2)

    def test_booking_create_duplicate_seat_fails(self):
        response = self.client.post(reverse('booking_create'), {
            'trip': self.trip.pk,
            'passenger_name': 'Rahim Uddin',
            'passenger_phone': '01733333333',
            'seat_number': 1,  # already taken by setUp booking
            'booking_status': 'confirmed',
            'payment_status': 'unpaid',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            Booking.objects.filter(
                passenger_name='Rahim Uddin').count(), 0)

    def test_route_create_post(self):
        response = self.client.post(reverse('route_create'), {
            'origin': 'Dhaka', 'destination': 'Khulna',
            'distance_km': 320, 'duration_minutes': 420,
            'fare': '1000.00',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Route.objects.filter(
            destination='Khulna').exists())

    def test_booking_search_filters_by_passenger(self):
        response = self.client.get(
            reverse('booking_list'), {'q': 'Karim'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Karim Hasan')
        response = self.client.get(
            reverse('booking_list'), {'q': 'Nobody'})
        self.assertNotContains(response, 'Karim Hasan')

    def test_route_with_trips_cannot_be_deleted(self):
        response = self.client.post(reverse(
            'route_delete', args=[self.trip.route.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Route.objects.filter(
            pk=self.trip.route.pk).exists())

    def test_booking_delete_post(self):
        response = self.client.post(reverse(
            'booking_delete', args=[self.booking.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Booking.objects.filter(
            pk=self.booking.pk).exists())
