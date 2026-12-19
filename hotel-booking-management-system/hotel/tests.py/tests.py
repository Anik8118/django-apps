"""Tests for the Hotel Booking Management System."""
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import Client, TestCase
from django.urls import reverse

from .models import Booking, Guest, Room


def future(days):
    return date.today() + timedelta(days=days)


class RoomModelTests(TestCase):
    def setUp(self):
        self.room = Room.objects.create(
            number='101', room_type='double', price_per_night='2500.00',
            capacity=2)

    def test_room_str(self):
        self.assertEqual(str(self.room), 'Room 101 (Double)')

    def test_room_is_available_by_default(self):
        self.assertTrue(self.room.is_available)
        self.assertEqual(self.room.status, 'available')

    def test_room_number_must_be_unique(self):
        with self.assertRaises(ValidationError):
            Room.objects.create(
                number='101', room_type='single',
                price_per_night='1500.00', capacity=1)

    def test_negative_price_rejected(self):
        with self.assertRaises(ValidationError):
            Room.objects.create(
                number='102', room_type='single',
                price_per_night='-100.00', capacity=1)

    def test_zero_capacity_rejected(self):
        with self.assertRaises(ValidationError):
            Room.objects.create(
                number='103', room_type='single',
                price_per_night='1500.00', capacity=0)

    def test_room_free_between_when_no_bookings(self):
        self.assertTrue(
            self.room.is_free_between(future(1), future(4)))


class GuestModelTests(TestCase):
    def setUp(self):
        self.guest = Guest.objects.create(
            first_name='Rahim', last_name='Uddin',
            phone='01711111111', email='rahim@example.com')

    def test_guest_str(self):
        self.assertEqual(str(self.guest), 'Rahim Uddin')

    def test_guest_email_must_be_unique(self):
        with self.assertRaises(ValidationError):
            Guest.objects.create(
                first_name='Karim', last_name='Ali',
                phone='01722222222', email='rahim@example.com')

    def test_guest_starts_with_no_bookings(self):
        self.assertEqual(self.guest.booking_count, 0)
        self.assertEqual(self.guest.total_spent, Decimal('0.00'))


class BookingModelTests(TestCase):
    def setUp(self):
        self.room = Room.objects.create(
            number='201', room_type='deluxe', price_per_night='4000.00',
            capacity=3)
        self.other_room = Room.objects.create(
            number='202', room_type='single', price_per_night='1500.00',
            capacity=1)
        self.guest = Guest.objects.create(
            first_name='Ayesha', last_name='Khan',
            phone='01833333333', email='ayesha@example.com')

    def make_booking(self, room=None, check_in=None, check_out=None,
                     status='confirmed'):
        return Booking.objects.create(
            guest=self.guest,
            room=room or self.room,
            check_in=check_in or future(1),
            check_out=check_out or future(4),
            status=status)

    def test_nights_and_total_bill(self):
        booking = self.make_booking()
        self.assertEqual(booking.nights, 3)
        self.assertEqual(booking.total_bill, Decimal('12000.00'))

    def test_single_night_bill(self):
        booking = self.make_booking(check_in=future(2), check_out=future(3))
        self.assertEqual(booking.nights, 1)
        self.assertEqual(booking.total_bill, Decimal('4000.00'))

    def test_bill_uses_room_price(self):
        booking = self.make_booking(room=self.other_room)
        self.assertEqual(booking.total_bill, Decimal('4500.00'))

    def test_past_check_in_rejected(self):
        with self.assertRaises(ValidationError):
            self.make_booking(check_in=date.today() - timedelta(days=1),
                              check_out=future(2))

    def test_today_check_in_allowed(self):
        booking = self.make_booking(check_in=date.today(),
                                    check_out=future(2))
        self.assertEqual(booking.nights, 2)

    def test_check_out_must_be_after_check_in(self):
        with self.assertRaises(ValidationError):
            self.make_booking(check_in=future(3), check_out=future(3))
        with self.assertRaises(ValidationError):
            self.make_booking(check_in=future(5), check_out=future(3))

    def test_overlapping_booking_blocked(self):
        self.make_booking(check_in=future(2), check_out=future(5))
        with self.assertRaises(ValidationError):
            self.make_booking(check_in=future(4), check_out=future(7))

    def test_booking_fully_inside_existing_blocked(self):
        self.make_booking(check_in=future(2), check_out=future(8))
        with self.assertRaises(ValidationError):
            self.make_booking(check_in=future(3), check_out=future(5))

    def test_booking_wrapping_existing_blocked(self):
        self.make_booking(check_in=future(3), check_out=future(5))
        with self.assertRaises(ValidationError):
            self.make_booking(check_in=future(2), check_out=future(6))

    def test_back_to_back_bookings_allowed(self):
        self.make_booking(check_in=future(2), check_out=future(5))
        # Starts the day the first booking ends: no overlap.
        second = self.make_booking(check_in=future(5), check_out=future(7))
        self.assertEqual(second.nights, 2)

    def test_overlap_on_other_room_allowed(self):
        self.make_booking(check_in=future(2), check_out=future(5))
        other = self.make_booking(room=self.other_room,
                                  check_in=future(3), check_out=future(6))
        self.assertEqual(other.room, self.other_room)

    def test_cancelled_booking_does_not_block(self):
        first = self.make_booking(check_in=future(2), check_out=future(5))
        first.status = 'cancelled'
        first.save()
        second = self.make_booking(check_in=future(3), check_out=future(6))
        self.assertEqual(second.nights, 3)

    def test_editing_own_booking_does_not_clash_with_itself(self):
        booking = self.make_booking(check_in=future(2), check_out=future(5))
        booking.check_out = future(6)
        booking.save()  # Must not raise for its own dates.
        self.assertEqual(booking.nights, 4)

    def test_maintenance_room_cannot_be_booked(self):
        self.room.status = 'maintenance'
        self.room.save()
        with self.assertRaises(ValidationError):
            self.make_booking()

    def test_check_in_occupies_room(self):
        booking = self.make_booking()
        booking.check_in_guest()
        self.assertEqual(booking.status, 'checked_in')
        self.room.refresh_from_db()
        self.assertEqual(self.room.status, 'occupied')

    def test_complete_frees_room(self):
        booking = self.make_booking()
        booking.check_in_guest()
        booking.complete()
        self.assertEqual(booking.status, 'completed')
        self.room.refresh_from_db()
        self.assertEqual(self.room.status, 'available')

    def test_cancel_frees_checked_in_room(self):
        booking = self.make_booking()
        booking.check_in_guest()
        booking.cancel()
        self.assertEqual(booking.status, 'cancelled')
        self.room.refresh_from_db()
        self.assertEqual(self.room.status, 'available')

    def test_cancel_completed_booking_rejected(self):
        booking = self.make_booking()
        booking.check_in_guest()
        booking.complete()
        with self.assertRaises(ValidationError):
            booking.cancel()

    def test_guest_total_spent_sums_bookings(self):
        self.make_booking(check_in=future(1), check_out=future(3))
        self.make_booking(room=self.other_room,
                          check_in=future(5), check_out=future(7))
        self.guest.refresh_from_db()
        self.assertEqual(self.guest.total_spent, Decimal('11000.00'))
        self.assertEqual(self.guest.booking_count, 2)


class BookingViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.room = Room.objects.create(
            number='301', room_type='suite', price_per_night='6000.00',
            capacity=4)
        self.guest = Guest.objects.create(
            first_name='Tanvir', last_name='Ahmed',
            phone='01944444444', email='tanvir@example.com')

    def test_dashboard_returns_200(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Total Rooms')

    def test_dashboard_stats(self):
        Booking.objects.create(
            guest=self.guest, room=self.room,
            check_in=date.today(), check_out=future(2))
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.context['total_rooms'], 1)
        self.assertEqual(response.context['available_rooms'], 1)
        self.assertEqual(response.context['today_checkins'], 1)
        self.assertEqual(response.context['revenue'],
                         Decimal('12000.00'))

    def test_dashboard_revenue_excludes_cancelled(self):
        booking = Booking.objects.create(
            guest=self.guest, room=self.room,
            check_in=future(1), check_out=future(3))
        booking.status = 'cancelled'
        booking.save()
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.context['revenue'], Decimal('0.00'))

    def test_room_pages_return_200(self):
        for url_name, kwargs in [
                ('room_list', {}),
                ('room_detail', {'pk': self.room.pk}),
                ('room_create', {}),
                ('room_update', {'pk': self.room.pk}),
                ('room_delete', {'pk': self.room.pk})]:
            response = self.client.get(reverse(url_name, kwargs=kwargs))
            self.assertEqual(response.status_code, 200, url_name)

    def test_guest_pages_return_200(self):
        for url_name, kwargs in [
                ('guest_list', {}),
                ('guest_detail', {'pk': self.guest.pk}),
                ('guest_create', {}),
                ('guest_update', {'pk': self.guest.pk}),
                ('guest_delete', {'pk': self.guest.pk})]:
            response = self.client.get(reverse(url_name, kwargs=kwargs))
            self.assertEqual(response.status_code, 200, url_name)

    def test_booking_pages_return_200(self):
        booking = Booking.objects.create(
            guest=self.guest, room=self.room,
            check_in=future(1), check_out=future(3))
        for url_name, kwargs in [
                ('booking_list', {}),
                ('booking_detail', {'pk': booking.pk}),
                ('booking_create', {}),
                ('booking_update', {'pk': booking.pk}),
                ('booking_delete', {'pk': booking.pk})]:
            response = self.client.get(reverse(url_name, kwargs=kwargs))
            self.assertEqual(response.status_code, 200, url_name)

    def test_create_room_via_form(self):
        response = self.client.post(reverse('room_create'), {
            'number': '302', 'room_type': 'double',
            'price_per_night': '3000.00', 'capacity': 2,
            'status': 'available', 'description': ''})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Room.objects.filter(number='302').exists())

    def test_create_guest_via_form(self):
        response = self.client.post(reverse('guest_create'), {
            'first_name': 'Nusrat', 'last_name': 'Jahan',
            'phone': '01555555555', 'email': 'nusrat@example.com',
            'address': ''})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Guest.objects.filter(email='nusrat@example.com').exists())

    def test_create_booking_via_form(self):
        response = self.client.post(reverse('booking_create'), {
            'guest': self.guest.pk, 'room': self.room.pk,
            'check_in': future(1).isoformat(),
            'check_out': future(4).isoformat(),
            'status': 'confirmed', 'notes': ''})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Booking.objects.count(), 1)

    def test_overlapping_booking_form_rejected(self):
        Booking.objects.create(
            guest=self.guest, room=self.room,
            check_in=future(2), check_out=future(5))
        response = self.client.post(reverse('booking_create'), {
            'guest': self.guest.pk, 'room': self.room.pk,
            'check_in': future(4).isoformat(),
            'check_out': future(7).isoformat(),
            'status': 'confirmed', 'notes': ''})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Booking.objects.count(), 1)
        self.assertContains(response, 'already booked')

    def test_past_check_in_form_rejected(self):
        response = self.client.post(reverse('booking_create'), {
            'guest': self.guest.pk, 'room': self.room.pk,
            'check_in': (date.today() - timedelta(days=2)).isoformat(),
            'check_out': future(2).isoformat(),
            'status': 'confirmed', 'notes': ''})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Booking.objects.count(), 0)
        self.assertContains(response, 'cannot be in the past')

    def test_check_in_action(self):
        booking = Booking.objects.create(
            guest=self.guest, room=self.room,
            check_in=date.today(), check_out=future(2))
        response = self.client.post(
            reverse('booking_check_in', args=[booking.pk]))
        self.assertEqual(response.status_code, 302)
        booking.refresh_from_db()
        self.assertEqual(booking.status, 'checked_in')

    def test_cancel_action_frees_dates(self):
        booking = Booking.objects.create(
            guest=self.guest, room=self.room,
            check_in=future(2), check_out=future(5))
        self.client.post(reverse('booking_cancel', args=[booking.pk]))
        replacement = Booking.objects.create(
            guest=self.guest, room=self.room,
            check_in=future(3), check_out=future(6))
        self.assertEqual(replacement.nights, 3)

    def test_room_list_search_and_filter(self):
        response = self.client.get(
            reverse('room_list'), {'q': '301', 'type': 'suite'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Room 301')
        response = self.client.get(
            reverse('room_list'), {'status': 'maintenance'})
        self.assertNotContains(response, 'Room 301')

    def test_booking_list_status_filter(self):
        Booking.objects.create(
            guest=self.guest, room=self.room,
            check_in=future(1), check_out=future(2),
            status='confirmed')
        response = self.client.get(
            reverse('booking_list'), {'status': 'cancelled'})
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Booking #')


class AdminTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_superuser(
            'admin', 'admin@example.com', 'password123')
        self.client.force_login(self.admin)
        self.room = Room.objects.create(
            number='401', room_type='double', price_per_night='2500.00',
            capacity=2)
        self.guest = Guest.objects.create(
            first_name='Sakib', last_name='Hossain',
            phone='01666666666', email='sakib@example.com')
        self.booking = Booking.objects.create(
            guest=self.guest, room=self.room,
            check_in=future(1), check_out=future(3))

    def test_admin_index_returns_200(self):
        response = self.client.get(reverse('admin:index'))
        self.assertEqual(response.status_code, 200)

    def test_admin_room_changelist_returns_200(self):
        response = self.client.get(reverse('admin:hotel_room_changelist'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '401')

    def test_admin_guest_changelist_returns_200(self):
        response = self.client.get(reverse('admin:hotel_guest_changelist'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sakib')

    def test_admin_booking_changelist_returns_200(self):
        response = self.client.get(
            reverse('admin:hotel_booking_changelist'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sakib')
