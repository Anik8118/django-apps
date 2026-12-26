"""Tests for the Event Management System."""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Category, Event, Organizer, Registration


def make_category(name='Conference'):
    category, _ = Category.objects.get_or_create(
        name=name, defaults={'description': 'Conferences'})
    return category


def make_organizer(name='Rahim Uddin', email='rahim@example.com'):
    organizer, _ = Organizer.objects.get_or_create(
        name=name, defaults={
            'email': email, 'phone': '01711111111',
            'organization': 'Dhaka Events Ltd.'})
    return organizer


def make_event(title='Dhaka Tech Conference 2027',
               category=None, organizer=None, days_from_now=10,
               duration_hours=8, capacity=100,
               ticket_price=Decimal('500.00'), status='upcoming'):
    start = timezone.now() + timedelta(days=days_from_now)
    return Event.objects.create(
        title=title, description='A tech conference in Dhaka',
        category=category or make_category(),
        organizer=organizer or make_organizer(),
        venue='Bangabandhu International Conference Center',
        start_datetime=start,
        end_datetime=start + timedelta(hours=duration_hours),
        capacity=capacity, ticket_price=ticket_price,
        status=status)


def make_registration(event=None, name='Karim Hasan',
                      email='karim@example.com',
                      phone='01722222222', tickets=1,
                      status='confirmed'):
    return Registration.objects.create(
        event=event or make_event(), attendee_name=name,
        attendee_email=email, attendee_phone=phone,
        number_of_tickets=tickets, status=status)


class CategoryTests(TestCase):
    def test_category_str(self):
        self.assertEqual(str(make_category()), 'Conference')

    def test_category_name_unique(self):
        make_category()
        with self.assertRaises(ValidationError):
            Category.objects.create(name='Conference')

    def test_category_event_count(self):
        category = make_category()
        self.assertEqual(category.event_count, 0)
        make_event(category=category)
        self.assertEqual(category.event_count, 1)


class OrganizerTests(TestCase):
    def test_organizer_str_with_organization(self):
        self.assertEqual(str(make_organizer()),
                         'Rahim Uddin (Dhaka Events Ltd.)')

    def test_organizer_str_without_organization(self):
        organizer = Organizer.objects.create(
            name='Solo Host', email='solo@example.com',
            phone='01733333333')
        self.assertEqual(str(organizer), 'Solo Host')

    def test_organizer_event_counts(self):
        organizer = make_organizer()
        make_event(organizer=organizer)
        make_event(organizer=organizer, title='Music Night',
                   status='cancelled')
        self.assertEqual(organizer.event_count, 2)
        self.assertEqual(organizer.upcoming_event_count, 1)


class EventTests(TestCase):
    def test_event_str(self):
        event = make_event()
        self.assertIn('Dhaka Tech Conference 2027', str(event))

    def test_end_before_start_blocked(self):
        start = timezone.now() + timedelta(days=5)
        with self.assertRaises(ValidationError):
            Event.objects.create(
                title='Bad Event', description='Bad times',
                category=make_category(), organizer=make_organizer(),
                venue='Dhaka', start_datetime=start,
                end_datetime=start - timedelta(hours=1),
                capacity=50, ticket_price=Decimal('100.00'))

    def test_zero_capacity_blocked(self):
        with self.assertRaises(ValidationError):
            make_event(capacity=0)

    def test_negative_ticket_price_blocked(self):
        with self.assertRaises(ValidationError):
            make_event(ticket_price=Decimal('-10.00'))

    def test_free_event_price_display(self):
        event = make_event(ticket_price=Decimal('0.00'))
        self.assertEqual(event.price_display, 'Free')

    def test_paid_event_price_display(self):
        self.assertEqual(make_event().price_display, '৳500')

    def test_is_past(self):
        past = make_event(days_from_now=-3, duration_hours=2)
        self.assertTrue(past.is_past)
        self.assertFalse(make_event().is_past)

    def test_seats_and_revenue(self):
        event = make_event(capacity=10,
                           ticket_price=Decimal('500.00'))
        make_registration(event=event, tickets=3)
        make_registration(event=event, name='Sara Ahmed',
                          email='sara@example.com', tickets=2)
        self.assertEqual(event.tickets_sold, 5)
        self.assertEqual(event.seats_available, 5)
        self.assertFalse(event.is_full)
        self.assertEqual(event.revenue, Decimal('2500.00'))

    def test_is_full(self):
        event = make_event(capacity=2)
        make_registration(event=event, tickets=2)
        self.assertTrue(event.is_full)
        self.assertEqual(event.seats_available, 0)

    def test_can_register(self):
        self.assertTrue(make_event().can_register)
        self.assertFalse(
            make_event(title='Cancelled Event',
                       status='cancelled').can_register)
        self.assertFalse(
            make_event(title='Old Event',
                       days_from_now=-3).can_register)
        full = make_event(title='Full Event', capacity=1)
        make_registration(event=full)
        self.assertFalse(full.can_register)


class RegistrationRuleTests(TestCase):
    def test_registration_str(self):
        self.assertEqual(
            str(make_registration()),
            'Karim Hasan — Dhaka Tech Conference 2027 (Confirmed)')

    def test_total_price(self):
        registration = make_registration(tickets=3)
        self.assertEqual(registration.total_price,
                         Decimal('1500.00'))

    def test_duplicate_email_blocked(self):
        event = make_event()
        make_registration(event=event)
        with self.assertRaises(ValidationError):
            Registration.objects.create(
                event=event, attendee_name='Karim Again',
                attendee_email='karim@example.com',
                attendee_phone='01799999999', number_of_tickets=1)

    def test_same_email_different_event_allowed(self):
        event1 = make_event()
        event2 = make_event(title='Music Night')
        make_registration(event=event1)
        registration = make_registration(event=event2)
        self.assertEqual(registration.status, 'confirmed')

    def test_capacity_blocked(self):
        event = make_event(capacity=2)
        make_registration(event=event, tickets=2)
        with self.assertRaises(ValidationError):
            Registration.objects.create(
                event=event, attendee_name='Late Comer',
                attendee_email='late@example.com',
                attendee_phone='01788888888', number_of_tickets=1)

    def test_capacity_exactly_full_allowed(self):
        event = make_event(capacity=3)
        make_registration(event=event, tickets=2)
        registration = make_registration(
            event=event, name='Sara Ahmed', email='sara@example.com',
            tickets=1)
        self.assertEqual(event.tickets_sold, 3)

    def test_cancelled_event_blocked(self):
        event = make_event(status='cancelled')
        with self.assertRaises(ValidationError):
            make_registration(event=event)

    def test_completed_event_blocked(self):
        event = make_event(status='completed')
        with self.assertRaises(ValidationError):
            make_registration(event=event)

    def test_past_event_blocked(self):
        event = make_event(days_from_now=-3, duration_hours=2)
        with self.assertRaises(ValidationError):
            make_registration(event=event)

    def test_cancel_frees_seat(self):
        event = make_event(capacity=1)
        registration = make_registration(event=event)
        self.assertTrue(event.is_full)
        registration.status = 'cancelled'
        registration.save()
        self.assertEqual(event.seats_available, 1)
        self.assertFalse(event.is_full)
        # Someone else can now take the seat.
        new_registration = make_registration(
            event=event, name='New Guest',
            email='new@example.com')
        self.assertEqual(new_registration.status, 'confirmed')

    def test_re_register_after_cancel_allowed(self):
        event = make_event(capacity=5)
        registration = make_registration(event=event)
        registration.status = 'cancelled'
        registration.save()
        again = make_registration(event=event)
        self.assertEqual(again.status, 'confirmed')

    def test_cancelled_registration_not_counted_in_revenue(self):
        event = make_event(capacity=10,
                           ticket_price=Decimal('500.00'))
        registration = make_registration(event=event, tickets=2)
        self.assertEqual(event.revenue, Decimal('1000.00'))
        registration.status = 'cancelled'
        registration.save()
        self.assertEqual(event.revenue, Decimal('0.00'))

    def test_zero_tickets_blocked(self):
        with self.assertRaises(ValidationError):
            make_registration(tickets=0)

    def test_duplicate_confirmed_blocked_at_db_level(self):
        # The partial unique constraint also guards duplicates
        # when validation is bypassed.
        event = make_event()
        make_registration(event=event)
        with self.assertRaises(IntegrityError):
            Registration.objects.bulk_create([
                Registration(
                    event=event, attendee_name='Karim Again',
                    attendee_email='karim@example.com',
                    attendee_phone='01799999999',
                    number_of_tickets=1)])


class ViewTests(TestCase):
    def setUp(self):
        self.event = make_event()
        make_registration(event=self.event)
        self.admin = User.objects.create_superuser(
            'admin', 'admin@example.com', 'password123')

    def test_dashboard_returns_200(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Total Events')
        self.assertContains(response, 'Total Revenue')

    def test_event_list_returns_200(self):
        response = self.client.get(reverse('event_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Dhaka Tech Conference 2027')

    def test_event_list_search(self):
        response = self.client.get(
            reverse('event_list'), {'q': 'Tech'})
        self.assertContains(response, 'Dhaka Tech Conference 2027')
        response = self.client.get(
            reverse('event_list'), {'q': 'NoSuchEvent'})
        self.assertNotContains(
            response, 'Dhaka Tech Conference 2027')

    def test_event_list_status_filter(self):
        make_event(title='Cancelled Show', status='cancelled')
        response = self.client.get(
            reverse('event_list'), {'status': 'cancelled'})
        self.assertContains(response, 'Cancelled Show')
        self.assertNotContains(
            response, 'Dhaka Tech Conference 2027')

    def test_event_detail_returns_200(self):
        response = self.client.get(
            reverse('event_detail', args=[self.event.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Dhaka Tech Conference 2027')
        self.assertContains(response, 'Karim Hasan')

    def test_event_create_page_returns_200(self):
        response = self.client.get(reverse('event_create'))
        self.assertEqual(response.status_code, 200)

    def test_registration_form_page_returns_200(self):
        response = self.client.get(
            reverse('event_register', args=[self.event.pk]))
        self.assertEqual(response.status_code, 200)

    def test_registration_create_via_post(self):
        response = self.client.post(
            reverse('event_register', args=[self.event.pk]), {
                'event': self.event.pk,
                'attendee_name': 'Nusrat Jahan',
                'attendee_email': 'nusrat@example.com',
                'attendee_phone': '01744444444',
                'number_of_tickets': 2,
                'status': 'confirmed'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.event.registrations.count(), 2)

    def test_registration_post_over_capacity_blocked(self):
        small = make_event(title='Tiny Workshop', capacity=1)
        response = self.client.post(
            reverse('event_register', args=[small.pk]), {
                'event': small.pk,
                'attendee_name': 'Greedy Guest',
                'attendee_email': 'greedy@example.com',
                'attendee_phone': '01755555555',
                'number_of_tickets': 2,
                'status': 'confirmed'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(small.registrations.count(), 0)
        self.assertContains(response, 'seat')

    def test_registration_post_duplicate_blocked(self):
        response = self.client.post(
            reverse('event_register', args=[self.event.pk]), {
                'event': self.event.pk,
                'attendee_name': 'Karim Again',
                'attendee_email': 'karim@example.com',
                'attendee_phone': '01766666666',
                'number_of_tickets': 1,
                'status': 'confirmed'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.event.registrations.count(), 1)

    def test_registration_cancel_via_post_frees_seat(self):
        registration = self.event.registrations.first()
        response = self.client.post(
            reverse('registration_cancel', args=[registration.pk]))
        self.assertEqual(response.status_code, 302)
        registration.refresh_from_db()
        self.assertEqual(registration.status, 'cancelled')
        self.assertEqual(self.event.seats_available, 100)

    def test_category_list_and_detail_return_200(self):
        self.assertEqual(
            self.client.get(reverse('category_list')).status_code,
            200)
        category = make_category()
        self.assertEqual(
            self.client.get(
                reverse('category_detail',
                        args=[category.pk])).status_code, 200)

    def test_organizer_list_and_detail_return_200(self):
        self.assertEqual(
            self.client.get(reverse('organizer_list')).status_code,
            200)
        organizer = make_organizer()
        self.assertEqual(
            self.client.get(
                reverse('organizer_detail',
                        args=[organizer.pk])).status_code, 200)

    def test_registration_list_returns_200(self):
        response = self.client.get(reverse('registration_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Karim Hasan')

    def test_admin_pages_return_200(self):
        self.client.force_login(self.admin)
        for url_name in ('admin:events_event_changelist',
                         'admin:events_registration_changelist',
                         'admin:events_category_changelist',
                         'admin:events_organizer_changelist'):
            response = self.client.get(reverse(url_name))
            self.assertEqual(response.status_code, 200)
        response = self.client.get(
            reverse('admin:events_event_change',
                    args=[self.event.pk]))
        self.assertEqual(response.status_code, 200)
