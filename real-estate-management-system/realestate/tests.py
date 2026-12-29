"""Tests for the Real Estate Management System."""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import (Agent, Client, Deal, Inquiry, Property,
                     SiteVisit)


def make_agent(name='Rahim Uddin', email='rahim@dhakahomes.com'):
    return Agent.objects.create(
        name=name, email=email, phone='01711111111',
        agency='Dhaka Homes Realty', commission_rate=Decimal('2.00'))


def default_agent():
    # One shared agent for helpers, so several properties in a
    # test do not try to create the same email twice.
    agent, _ = Agent.objects.get_or_create(
        email='rahim@dhakahomes.com',
        defaults={'name': 'Rahim Uddin', 'phone': '01711111111',
                  'agency': 'Dhaka Homes Realty',
                  'commission_rate': Decimal('2.00')})
    return agent


def make_client(name='Karim Hasan', phone='01722222222',
                client_type='buyer', budget=Decimal('9000000.00')):
    return Client.objects.create(
        name=name, email='karim@example.com', phone=phone,
        client_type=client_type, budget=budget,
        preferred_area='Dhanmondi')


def make_property(agent=None, title='3-bed flat in Dhanmondi',
                  status='available', purpose='sale',
                  price=Decimal('8500000.00')):
    return Property.objects.create(
        title=title, property_type='flat', purpose=purpose,
        price=price, area_sqft=Decimal('1250.00'), bedrooms=3,
        bathrooms=2, location='Dhanmondi',
        address='House 12, Road 5, Dhanmondi, Dhaka',
        status=status, agent=agent or default_agent(),
        description='Bright 3-bed flat with a balcony.')


def make_inquiry(prop=None, client=None, name='Karim Hasan',
                 email='karim@example.com', phone='01722222222'):
    return Inquiry.objects.create(
        property=prop or make_property(),
        client=client, name=name, email=email, phone=phone,
        message='Is the flat still available?')


def make_visit(prop=None, client=None, agent=None,
               hours_ahead=24, status='scheduled'):
    prop = prop or make_property()
    return SiteVisit.objects.create(
        property=prop, client=client or make_client(),
        agent=agent or prop.agent,
        scheduled_at=timezone.now() + timedelta(hours=hours_ahead),
        status=status)


def make_deal(prop=None, client=None, agent=None,
              price=Decimal('8200000.00'), status='pending'):
    prop = prop or make_property()
    return Deal.objects.create(
        property=prop, client=client or make_client(),
        agent=agent or prop.agent, agreed_price=price,
        commission=Decimal('164000.00'), status=status)


class AgentTests(TestCase):
    def test_agent_str(self):
        self.assertEqual(str(make_agent()),
                         'Rahim Uddin (Dhaka Homes Realty)')

    def test_duplicate_email_blocked(self):
        make_agent()
        with self.assertRaises(ValidationError):
            Agent.objects.create(
                name='Copy Agent', email='rahim@dhakahomes.com',
                phone='01733333333')

    def test_duplicate_email_blocked_at_db_level(self):
        make_agent()
        with self.assertRaises(IntegrityError):
            Agent.objects.bulk_create([
                Agent(name='Copy Agent',
                      email='rahim@dhakahomes.com',
                      phone='01733333333')])

    def test_commission_over_100_blocked(self):
        with self.assertRaises(ValidationError):
            Agent.objects.create(
                name='Greedy Agent', email='greedy@example.com',
                phone='01744444444',
                commission_rate=Decimal('150.00'))

    def test_negative_commission_blocked(self):
        with self.assertRaises(ValidationError):
            Agent.objects.create(
                name='Odd Agent', email='odd@example.com',
                phone='01755555555',
                commission_rate=Decimal('-1.00'))

    def test_agent_counts(self):
        agent = make_agent()
        make_property(agent=agent)
        make_property(agent=agent, title='Plot in Uttara',
                      status='sold')
        self.assertEqual(agent.property_count, 2)
        self.assertEqual(agent.available_property_count, 1)


class ClientTests(TestCase):
    def test_client_str(self):
        self.assertEqual(str(make_client()),
                         'Karim Hasan — Buyer')

    def test_negative_budget_blocked(self):
        with self.assertRaises(ValidationError):
            Client.objects.create(
                name='Broke Buyer', phone='01766666666',
                budget=Decimal('-5000.00'))

    def test_budget_display(self):
        self.assertEqual(make_client().budget_display,
                         '\u09f39,000,000')

    def test_client_counts(self):
        client = make_client()
        prop = make_property()
        make_visit(prop=prop, client=client)
        make_deal(prop=prop, client=client)
        self.assertEqual(client.visit_count, 1)
        self.assertEqual(client.deal_count, 1)


class PropertyTests(TestCase):
    def test_property_str(self):
        self.assertEqual(
            str(make_property()),
            '3-bed flat in Dhanmondi — Flat / Apartment in '
            'Dhanmondi')

    def test_price_display(self):
        self.assertEqual(make_property().price_display,
                         '\u09f38,500,000')

    def test_zero_price_blocked(self):
        with self.assertRaises(ValidationError):
            make_property(price=Decimal('0.00'))

    def test_negative_price_blocked(self):
        with self.assertRaises(ValidationError):
            make_property(price=Decimal('-100000.00'))

    def test_zero_area_blocked(self):
        agent = make_agent()
        with self.assertRaises(ValidationError):
            Property.objects.create(
                title='No area flat', property_type='flat',
                purpose='sale', price=Decimal('5000000.00'),
                area_sqft=Decimal('0.00'), bedrooms=2,
                bathrooms=1, location='Mirpur', agent=agent)

    def test_negative_bedrooms_blocked(self):
        agent = make_agent()
        with self.assertRaises(ValidationError):
            Property.objects.create(
                title='Odd flat', property_type='flat',
                purpose='sale', price=Decimal('5000000.00'),
                area_sqft=Decimal('1000.00'), bedrooms=-1,
                bathrooms=1, location='Mirpur', agent=agent)

    def test_negative_bathrooms_blocked(self):
        agent = make_agent()
        with self.assertRaises(ValidationError):
            Property.objects.create(
                title='Odd flat', property_type='flat',
                purpose='sale', price=Decimal('5000000.00'),
                area_sqft=Decimal('1000.00'), bedrooms=2,
                bathrooms=-2, location='Mirpur', agent=agent)

    def test_is_available_and_is_closed(self):
        available = make_property()
        self.assertTrue(available.is_available)
        self.assertFalse(available.is_closed)
        sold = make_property(title='Sold flat', status='sold')
        self.assertFalse(sold.is_available)
        self.assertTrue(sold.is_closed)


class InquiryTests(TestCase):
    def test_inquiry_str(self):
        inquiry = make_inquiry()
        self.assertIn('Karim Hasan about "3-bed flat in '
                      'Dhanmondi"', str(inquiry))

    def test_duplicate_inquiry_blocked(self):
        prop = make_property()
        make_inquiry(prop=prop)
        with self.assertRaises(ValidationError):
            make_inquiry(prop=prop)

    def test_duplicate_inquiry_blocked_at_db_level(self):
        prop = make_property()
        make_inquiry(prop=prop)
        with self.assertRaises(IntegrityError):
            Inquiry.objects.bulk_create([
                Inquiry(property=prop, name='Karim Hasan',
                        email='karim@example.com',
                        phone='01722222222')])

    def test_same_contact_different_property_allowed(self):
        prop1 = make_property()
        prop2 = make_property(title='House in Uttara')
        make_inquiry(prop=prop1)
        second = make_inquiry(prop=prop2)
        self.assertEqual(second.property, prop2)

    def test_different_phone_same_property_allowed(self):
        prop = make_property()
        make_inquiry(prop=prop)
        other = make_inquiry(prop=prop, name='Sara Ahmed',
                             email='sara@example.com',
                             phone='01777777777')
        self.assertEqual(other.name, 'Sara Ahmed')


class SiteVisitTests(TestCase):
    def test_visit_str(self):
        visit = make_visit()
        self.assertIn('Karim Hasan visits "3-bed flat in '
                      'Dhanmondi"', str(visit))

    def test_past_visit_blocked(self):
        with self.assertRaises(ValidationError):
            make_visit(hours_ahead=-2)

    def test_visit_on_sold_property_blocked(self):
        prop = make_property(status='sold')
        with self.assertRaises(ValidationError):
            make_visit(prop=prop)

    def test_visit_on_rented_property_blocked(self):
        prop = make_property(status='rented', purpose='rent')
        with self.assertRaises(ValidationError):
            make_visit(prop=prop)

    def test_visit_on_booked_property_allowed(self):
        prop = make_property(status='booked')
        visit = make_visit(prop=prop)
        self.assertEqual(visit.property, prop)

    def test_double_booking_blocked(self):
        prop = make_property()
        client = make_client()
        slot = timezone.now() + timedelta(hours=24)
        SiteVisit.objects.create(
            property=prop, client=client, agent=prop.agent,
            scheduled_at=slot)
        with self.assertRaises(ValidationError):
            SiteVisit.objects.create(
                property=prop,
                client=make_client(name='Sara Ahmed',
                                   phone='01788888888'),
                agent=prop.agent, scheduled_at=slot)

    def test_double_booking_blocked_at_db_level(self):
        prop = make_property()
        client = make_client()
        slot = timezone.now() + timedelta(hours=24)
        SiteVisit.objects.create(
            property=prop, client=client, agent=prop.agent,
            scheduled_at=slot)
        with self.assertRaises(IntegrityError):
            SiteVisit.objects.bulk_create([
                SiteVisit(property=prop, client=client,
                          agent=prop.agent, scheduled_at=slot)])

    def test_same_slot_different_property_allowed(self):
        slot = timezone.now() + timedelta(hours=24)
        client = make_client()
        prop1 = make_property()
        prop2 = make_property(title='House in Uttara')
        SiteVisit.objects.create(
            property=prop1, client=client, agent=prop1.agent,
            scheduled_at=slot)
        other = SiteVisit.objects.create(
            property=prop2, client=client, agent=prop2.agent,
            scheduled_at=slot)
        self.assertEqual(other.property, prop2)

    def test_cancelled_visit_frees_slot(self):
        prop = make_property()
        client = make_client()
        slot = timezone.now() + timedelta(hours=24)
        old = SiteVisit.objects.create(
            property=prop, client=client, agent=prop.agent,
            scheduled_at=slot)
        old.status = 'cancelled'
        old.save()
        new = SiteVisit.objects.create(
            property=prop, client=client, agent=prop.agent,
            scheduled_at=slot)
        self.assertEqual(new.status, 'scheduled')

    def test_completing_sets_completed_at(self):
        visit = make_visit()
        self.assertIsNone(visit.completed_at)
        visit.status = 'completed'
        visit.save()
        self.assertIsNotNone(visit.completed_at)

    def test_is_open_and_is_completed(self):
        prop = make_property()
        client = make_client()
        visit = make_visit(prop=prop, client=client)
        self.assertTrue(visit.is_open)
        self.assertFalse(visit.is_completed)
        done = make_visit(prop=prop, client=client,
                          hours_ahead=48, status='completed')
        self.assertTrue(done.is_completed)
        self.assertFalse(done.is_open)


class DealTests(TestCase):
    def test_deal_str(self):
        self.assertIn('Deal: "3-bed flat in Dhanmondi" for '
                      'Karim Hasan', str(make_deal()))

    def test_zero_agreed_price_blocked(self):
        with self.assertRaises(ValidationError):
            make_deal(price=Decimal('0.00'))

    def test_deal_on_sold_property_blocked(self):
        prop = make_property(status='sold')
        with self.assertRaises(ValidationError):
            make_deal(prop=prop)

    def test_deal_on_rented_property_blocked(self):
        prop = make_property(status='rented', purpose='rent')
        with self.assertRaises(ValidationError):
            make_deal(prop=prop)

    def test_deal_on_booked_property_allowed(self):
        prop = make_property(status='booked')
        deal = make_deal(prop=prop)
        self.assertEqual(deal.property, prop)

    def test_completing_sale_marks_property_sold(self):
        prop = make_property()
        deal = make_deal(prop=prop, status='pending')
        deal.status = 'completed'
        deal.save()
        prop.refresh_from_db()
        self.assertEqual(prop.status, 'sold')

    def test_completing_rent_marks_property_rented(self):
        prop = make_property(purpose='rent',
                             price=Decimal('45000.00'))
        deal = make_deal(prop=prop, price=Decimal('45000.00'))
        deal.status = 'completed'
        deal.save()
        prop.refresh_from_db()
        self.assertEqual(prop.status, 'rented')

    def test_total_completed_value(self):
        make_deal(status='completed')
        make_deal(price=Decimal('5000000.00'),
                  status='completed')
        make_deal(status='pending')
        self.assertEqual(Deal.total_completed_value(),
                         Decimal('13200000.00'))

    def test_total_completed_value_empty(self):
        self.assertEqual(Deal.total_completed_value(),
                         Decimal('0.00'))


class ViewTests(TestCase):
    def setUp(self):
        self.agent = make_agent()
        self.buyer = make_client()
        self.property = make_property(agent=self.agent)
        self.inquiry = make_inquiry(prop=self.property,
                                    client=self.buyer)
        self.visit = make_visit(prop=self.property,
                                client=self.buyer,
                                agent=self.agent)
        self.deal = make_deal(prop=self.property,
                              client=self.buyer,
                              agent=self.agent)
        self.admin = User.objects.create_superuser(
            'admin', 'admin@example.com', 'password123')

    def test_dashboard_returns_200(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Total Properties')
        self.assertContains(response, 'Available Properties')
        self.assertContains(response, 'Total Agents')
        self.assertContains(response, 'Total Clients')
        self.assertContains(response, 'Upcoming Site Visits')
        self.assertContains(response, 'Total Deal Value')
        self.assertContains(response, '3-bed flat in Dhanmondi')
        self.assertContains(response, 'Rahim Uddin')
        self.assertContains(response, 'Karim Hasan')

    def test_property_list_returns_200(self):
        response = self.client.get(reverse('property_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '3-bed flat in Dhanmondi')

    def test_property_list_search(self):
        response = self.client.get(
            reverse('property_list'), {'q': 'Dhanmondi'})
        self.assertContains(response, '3-bed flat in Dhanmondi')
        response = self.client.get(
            reverse('property_list'), {'q': 'NoSuchPlace'})
        self.assertNotContains(response, '3-bed flat in Dhanmondi')

    def test_property_list_type_filter(self):
        make_property(title='House in Uttara',
                      agent=self.agent)
        Property.objects.filter(
            pk=self.property.pk).update(property_type='plot')
        response = self.client.get(
            reverse('property_list'), {'type': 'flat'})
        self.assertContains(response, 'House in Uttara')
        self.assertNotContains(response, '3-bed flat in Dhanmondi')

    def test_property_list_status_filter(self):
        make_property(title='Sold flat', status='sold',
                      agent=self.agent)
        response = self.client.get(
            reverse('property_list'), {'status': 'sold'})
        self.assertContains(response, 'Sold flat')
        self.assertNotContains(response, '3-bed flat in Dhanmondi')

    def test_property_detail_returns_200(self):
        response = self.client.get(
            reverse('property_detail', args=[self.property.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Karim Hasan')
        self.assertContains(response, 'Rahim Uddin')

    def test_property_create_via_post(self):
        response = self.client.post(reverse('property_create'), {
            'title': '2-bed flat in Mirpur',
            'property_type': 'flat', 'purpose': 'rent',
            'price': '35000.00', 'area_sqft': '950.00',
            'bedrooms': '2', 'bathrooms': '1',
            'location': 'Mirpur', 'address': '',
            'status': 'available', 'agent': self.agent.pk,
            'description': '', 'listed_date': '2026-12-29'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Property.objects.filter(
            title='2-bed flat in Mirpur').exists())

    def test_property_create_invalid_price_blocked(self):
        response = self.client.post(reverse('property_create'), {
            'title': 'Free flat', 'property_type': 'flat',
            'purpose': 'sale', 'price': '0.00',
            'area_sqft': '950.00', 'bedrooms': '2',
            'bathrooms': '1', 'location': 'Mirpur',
            'address': '', 'status': 'available',
            'agent': self.agent.pk, 'description': '',
            'listed_date': '2026-12-29'})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Property.objects.filter(
            title='Free flat').exists())

    def test_agent_list_returns_200(self):
        response = self.client.get(reverse('agent_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Rahim Uddin')

    def test_agent_detail_returns_200(self):
        response = self.client.get(
            reverse('agent_detail', args=[self.agent.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '3-bed flat in Dhanmondi')

    def test_agent_create_via_post(self):
        response = self.client.post(reverse('agent_create'), {
            'name': 'Nusrat Jahan',
            'email': 'nusrat@dhakahomes.com',
            'phone': '01799999999', 'agency': 'City Realty',
            'commission_rate': '2.50', 'is_active': 'on'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Agent.objects.filter(
            email='nusrat@dhakahomes.com').exists())

    def test_agent_with_properties_cannot_be_deleted(self):
        response = self.client.post(
            reverse('agent_delete', args=[self.agent.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Agent.objects.filter(pk=self.agent.pk).exists())

    def test_client_list_returns_200(self):
        response = self.client.get(reverse('client_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Karim Hasan')

    def test_client_detail_returns_200(self):
        response = self.client.get(
            reverse('client_detail', args=[self.buyer.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '3-bed flat in Dhanmondi')

    def test_client_create_via_post(self):
        response = self.client.post(reverse('client_create'), {
            'name': 'Sara Ahmed', 'email': 'sara@example.com',
            'phone': '01700000000', 'client_type': 'renter',
            'budget': '50000.00', 'preferred_area': 'Uttara'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Client.objects.filter(
            name='Sara Ahmed').exists())

    def test_inquiry_list_returns_200(self):
        response = self.client.get(reverse('inquiry_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Karim Hasan')

    def test_inquiry_detail_returns_200(self):
        response = self.client.get(
            reverse('inquiry_detail', args=[self.inquiry.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '3-bed flat in Dhanmondi')

    def test_inquiry_create_via_post(self):
        response = self.client.post(reverse('inquiry_create'), {
            'property': self.property.pk, 'client': '',
            'name': 'Tanvir Rahman',
            'email': 'tanvir@example.com', 'phone': '01712121212',
            'message': 'Can I visit on Friday?',
            'status': 'new'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Inquiry.objects.filter(
            email='tanvir@example.com').exists())

    def test_duplicate_inquiry_via_post_blocked(self):
        response = self.client.post(reverse('inquiry_create'), {
            'property': self.property.pk, 'client': '',
            'name': 'Karim Hasan', 'email': 'karim@example.com',
            'phone': '01722222222', 'message': 'Again?',
            'status': 'new'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Inquiry.objects.filter(
            property=self.property).count(), 1)

    def test_visit_list_returns_200(self):
        response = self.client.get(reverse('visit_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Karim Hasan')

    def test_visit_form_returns_200(self):
        response = self.client.get(reverse('visit_create'))
        self.assertEqual(response.status_code, 200)

    def test_visit_detail_returns_200(self):
        response = self.client.get(
            reverse('visit_detail', args=[self.visit.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '3-bed flat in Dhanmondi')

    def test_visit_create_via_post(self):
        slot = (timezone.now()
                + timedelta(hours=72)).strftime('%Y-%m-%dT%H:%M')
        response = self.client.post(reverse('visit_create'), {
            'property': self.property.pk,
            'client': self.buyer.pk, 'agent': self.agent.pk,
            'scheduled_at': slot, 'status': 'scheduled',
            'notes': ''})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(SiteVisit.objects.filter(
            property=self.property).count(), 2)

    def test_visit_on_sold_property_via_post_blocked(self):
        sold = make_property(title='Sold flat', status='sold',
                             agent=self.agent)
        slot = (timezone.now()
                + timedelta(hours=72)).strftime('%Y-%m-%dT%H:%M')
        response = self.client.post(reverse('visit_create'), {
            'property': sold.pk, 'client': self.buyer.pk,
            'agent': self.agent.pk, 'scheduled_at': slot,
            'status': 'scheduled', 'notes': ''})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(SiteVisit.objects.filter(
            property=sold).exists())

    def test_visit_double_booking_via_post_blocked(self):
        slot = self.visit.scheduled_at.replace(
            second=0, microsecond=0)
        SiteVisit.objects.filter(
            pk=self.visit.pk).update(scheduled_at=slot)
        response = self.client.post(reverse('visit_create'), {
            'property': self.property.pk,
            'client': self.buyer.pk, 'agent': self.agent.pk,
            'scheduled_at': slot.strftime('%Y-%m-%dT%H:%M'),
            'status': 'scheduled', 'notes': ''})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(SiteVisit.objects.filter(
            property=self.property).count(), 1)

    def test_visit_mark_completed_via_post(self):
        response = self.client.post(
            reverse('visit_mark',
                    args=[self.visit.pk, 'completed']))
        self.assertEqual(response.status_code, 302)
        self.visit.refresh_from_db()
        self.assertEqual(self.visit.status, 'completed')
        self.assertIsNotNone(self.visit.completed_at)

    def test_visit_cancel_frees_slot_via_post(self):
        response = self.client.post(
            reverse('visit_mark',
                    args=[self.visit.pk, 'cancelled']))
        self.assertEqual(response.status_code, 302)
        slot = self.visit.scheduled_at.strftime('%Y-%m-%dT%H:%M')
        response = self.client.post(reverse('visit_create'), {
            'property': self.property.pk,
            'client': self.buyer.pk, 'agent': self.agent.pk,
            'scheduled_at': slot, 'status': 'scheduled',
            'notes': ''})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(SiteVisit.objects.filter(
            property=self.property,
            status='scheduled').count(), 1)

    def test_deal_list_returns_200(self):
        response = self.client.get(reverse('deal_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Karim Hasan')

    def test_deal_detail_returns_200(self):
        response = self.client.get(
            reverse('deal_detail', args=[self.deal.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '3-bed flat in Dhanmondi')

    def test_deal_create_via_post(self):
        other = make_property(title='Plot in Purbachal',
                              agent=self.agent)
        response = self.client.post(reverse('deal_create'), {
            'property': other.pk, 'client': self.buyer.pk,
            'agent': self.agent.pk, 'agreed_price': '6000000.00',
            'commission': '120000.00',
            'deal_date': '2026-12-29', 'status': 'pending',
            'notes': ''})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Deal.objects.filter(
            property=other).exists())

    def test_deal_on_sold_property_via_post_blocked(self):
        sold = make_property(title='Sold flat', status='sold',
                             agent=self.agent)
        response = self.client.post(reverse('deal_create'), {
            'property': sold.pk, 'client': self.buyer.pk,
            'agent': self.agent.pk, 'agreed_price': '6000000.00',
            'commission': '120000.00',
            'deal_date': '2026-12-29', 'status': 'pending',
            'notes': ''})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Deal.objects.filter(
            property=sold).exists())

    def test_deal_mark_completed_marks_property_sold(self):
        response = self.client.post(
            reverse('deal_mark',
                    args=[self.deal.pk, 'completed']))
        self.assertEqual(response.status_code, 302)
        self.property.refresh_from_db()
        self.assertEqual(self.property.status, 'sold')
        self.deal.refresh_from_db()
        self.assertEqual(self.deal.status, 'completed')

    def test_admin_pages_return_200(self):
        self.client.force_login(self.admin)
        for url_name in ('admin:realestate_agent_changelist',
                         'admin:realestate_client_changelist',
                         'admin:realestate_property_changelist',
                         'admin:realestate_inquiry_changelist',
                         'admin:realestate_sitevisit_changelist',
                         'admin:realestate_deal_changelist'):
            response = self.client.get(reverse(url_name))
            self.assertEqual(response.status_code, 200)
        response = self.client.get(
            reverse('admin:realestate_property_change',
                    args=[self.property.pk]))
        self.assertEqual(response.status_code, 200)
