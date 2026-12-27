"""Tests for the Customer Relationship Management System."""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Contact, Customer, Deal, Interaction


def make_customer(name='Rahim Uddin', email='rahim@example.com',
                  company='Dhaka Garments Ltd.',
                  status='customer'):
    return Customer.objects.create(
        name=name, company=company, email=email,
        phone='01711111111', address='Dhaka, Bangladesh',
        status=status, source='referral')


def make_contact(customer=None, name='Karim Hasan',
                 email='karim@example.com'):
    return Contact.objects.create(
        customer=customer or make_customer(), name=name,
        role='Purchasing Manager', email=email,
        phone='01722222222')


def make_deal(customer=None, title='Annual supply contract',
              value=Decimal('500000.00'), stage='proposal',
              probability=50, days_to_close=30):
    return Deal.objects.create(
        customer=customer or make_customer(), title=title,
        value=value, stage=stage, probability=probability,
        expected_close_date=timezone.localdate()
        + timedelta(days=days_to_close))


def make_interaction(customer=None, deal=None,
                     subject='Introductory call',
                     interaction_type='call',
                     follow_up_days=None):
    kwargs = {
        'customer': customer or make_customer(),
        'interaction_type': interaction_type,
        'subject': subject,
        'notes': 'Discussed requirements.',
        'interaction_date': timezone.now()
        - timedelta(hours=1),
    }
    if deal is not None:
        kwargs['deal'] = deal
    if follow_up_days is not None:
        kwargs['follow_up_date'] = (
            timezone.localdate() + timedelta(days=follow_up_days))
    return Interaction.objects.create(**kwargs)


class CustomerTests(TestCase):
    def test_customer_str_with_company(self):
        self.assertEqual(str(make_customer()),
                         'Rahim Uddin (Dhaka Garments Ltd.)')

    def test_customer_str_without_company(self):
        customer = Customer.objects.create(
            name='Solo Buyer', email='solo@example.com',
            phone='01733333333')
        self.assertEqual(str(customer), 'Solo Buyer')

    def test_duplicate_email_blocked(self):
        make_customer()
        with self.assertRaises(ValidationError):
            Customer.objects.create(
                name='Someone Else', email='rahim@example.com',
                phone='01744444444')

    def test_duplicate_email_blocked_at_db_level(self):
        make_customer()
        with self.assertRaises(IntegrityError):
            Customer.objects.bulk_create([
                Customer(name='Someone Else',
                         email='rahim@example.com',
                         phone='01744444444')])

    def test_customer_counts_and_values(self):
        customer = make_customer()
        make_contact(customer=customer)
        make_deal(customer=customer, value=Decimal('100000.00'))
        make_deal(customer=customer, title='Second deal',
                  value=Decimal('50000.00'), stage='won')
        make_interaction(customer=customer)
        self.assertEqual(customer.contact_count, 1)
        self.assertEqual(customer.deal_count, 2)
        self.assertEqual(customer.open_deal_count, 1)
        self.assertEqual(customer.open_deal_value,
                         Decimal('100000.00'))
        self.assertEqual(customer.won_deal_value,
                         Decimal('50000.00'))
        self.assertEqual(customer.interaction_count, 1)


class ContactTests(TestCase):
    def test_contact_str(self):
        self.assertEqual(str(make_contact()),
                         'Karim Hasan — Rahim Uddin')

    def test_same_email_different_customer_allowed(self):
        customer1 = make_customer()
        customer2 = make_customer(name='Sara Ahmed',
                                  email='sara@example.com')
        make_contact(customer=customer1)
        contact = make_contact(customer=customer2)
        self.assertEqual(contact.customer, customer2)

    def test_duplicate_email_same_customer_blocked(self):
        customer = make_customer()
        make_contact(customer=customer)
        with self.assertRaises(ValidationError):
            Contact.objects.create(
                customer=customer, name='Karim Again',
                email='karim@example.com')

    def test_duplicate_email_same_customer_blocked_at_db(self):
        customer = make_customer()
        make_contact(customer=customer)
        with self.assertRaises(IntegrityError):
            Contact.objects.bulk_create([
                Contact(customer=customer, name='Karim Again',
                        email='karim@example.com')])


class DealTests(TestCase):
    def test_deal_str(self):
        self.assertEqual(str(make_deal()),
                         'Annual supply contract — Rahim Uddin')

    def test_value_display(self):
        self.assertEqual(make_deal().value_display, '৳500,000')

    def test_expected_value(self):
        deal = make_deal(value=Decimal('200000.00'),
                         probability=25)
        self.assertEqual(deal.expected_value, Decimal('50000.00'))

    def test_negative_value_blocked(self):
        with self.assertRaises(ValidationError):
            make_deal(value=Decimal('-100.00'))

    def test_probability_over_100_blocked(self):
        with self.assertRaises(ValidationError):
            make_deal(probability=101)

    def test_open_deal_past_close_date_blocked(self):
        with self.assertRaises(ValidationError):
            make_deal(days_to_close=-5)

    def test_won_deal_past_close_date_allowed(self):
        deal = make_deal(stage='won', days_to_close=-5)
        self.assertEqual(deal.stage, 'won')
        self.assertIsNotNone(deal.closed_at)

    def test_closing_sets_closed_at(self):
        deal = make_deal()
        self.assertIsNone(deal.closed_at)
        deal.stage = 'won'
        deal.save()
        self.assertIsNotNone(deal.closed_at)

    def test_closed_deal_cannot_be_edited(self):
        deal = make_deal(stage='won')
        deal.title = 'Changed title'
        with self.assertRaises(ValidationError):
            deal.save()

    def test_closed_deal_cannot_be_reopened(self):
        deal = make_deal(stage='lost')
        deal.stage = 'negotiation'
        with self.assertRaises(ValidationError):
            deal.save()

    def test_open_deal_can_move_stage(self):
        deal = make_deal(stage='lead')
        deal.stage = 'negotiation'
        deal.save()
        deal.refresh_from_db()
        self.assertEqual(deal.stage, 'negotiation')

    def test_is_open_and_is_closed(self):
        customer = make_customer()
        self.assertTrue(make_deal(customer=customer).is_open)
        self.assertFalse(make_deal(customer=customer).is_closed)
        self.assertTrue(make_deal(customer=customer,
                                  title='Won deal',
                                  stage='won').is_closed)


class InteractionTests(TestCase):
    def test_interaction_str(self):
        self.assertEqual(
            str(make_interaction()),
            'Call: Introductory call — Rahim Uddin')

    def test_future_interaction_date_blocked(self):
        customer = make_customer()
        with self.assertRaises(ValidationError):
            Interaction.objects.create(
                customer=customer, subject='Future call',
                interaction_date=timezone.now()
                + timedelta(hours=2))

    def test_past_follow_up_date_blocked(self):
        with self.assertRaises(ValidationError):
            make_interaction(follow_up_days=-1)

    def test_follow_up_today_allowed(self):
        interaction = make_interaction(follow_up_days=0)
        self.assertFalse(interaction.is_overdue)

    def test_follow_up_in_future_allowed(self):
        interaction = make_interaction(follow_up_days=3)
        self.assertFalse(interaction.is_overdue)

    def test_is_overdue(self):
        # Created with a future date, then the date passes:
        # simulate by setting the date directly in the DB.
        interaction = make_interaction(follow_up_days=1)
        Interaction.objects.filter(pk=interaction.pk).update(
            follow_up_date=timezone.localdate()
            - timedelta(days=1))
        interaction.refresh_from_db()
        self.assertTrue(interaction.is_overdue)

    def test_customer_overdue_follow_up_count(self):
        customer = make_customer()
        make_interaction(customer=customer, follow_up_days=2)
        overdue = make_interaction(
            customer=customer, subject='Old call',
            follow_up_days=1)
        Interaction.objects.filter(pk=overdue.pk).update(
            follow_up_date=timezone.localdate()
            - timedelta(days=2))
        self.assertEqual(customer.overdue_follow_up_count, 1)


class ViewTests(TestCase):
    def setUp(self):
        self.customer = make_customer()
        self.deal = make_deal(customer=self.customer)
        make_contact(customer=self.customer)
        make_interaction(customer=self.customer, deal=self.deal)
        self.admin = User.objects.create_superuser(
            'admin', 'admin@example.com', 'password123')

    def test_dashboard_returns_200(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Total Customers')
        self.assertContains(response, 'Pipeline Value')
        self.assertContains(response, 'Rahim Uddin')

    def test_customer_list_returns_200(self):
        response = self.client.get(reverse('customer_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Rahim Uddin')

    def test_customer_list_search(self):
        response = self.client.get(
            reverse('customer_list'), {'q': 'Rahim'})
        self.assertContains(response, 'Rahim Uddin')
        response = self.client.get(
            reverse('customer_list'), {'q': 'NoSuchCustomer'})
        self.assertNotContains(response, 'Rahim Uddin')

    def test_customer_list_status_filter(self):
        make_customer(name='New Lead', email='lead@example.com',
                      status='lead')
        response = self.client.get(
            reverse('customer_list'), {'status': 'lead'})
        self.assertContains(response, 'New Lead')
        self.assertNotContains(response, 'Rahim Uddin')

    def test_customer_detail_returns_200(self):
        response = self.client.get(
            reverse('customer_detail', args=[self.customer.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Karim Hasan')
        self.assertContains(response, 'Annual supply contract')
        self.assertContains(response, 'Introductory call')

    def test_customer_create_via_post(self):
        response = self.client.post(reverse('customer_create'), {
            'name': 'Nusrat Jahan', 'company': '',
            'email': 'nusrat@example.com', 'phone': '01755555555',
            'address': '', 'status': 'lead', 'source': 'website'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Customer.objects.filter(
            email='nusrat@example.com').exists())

    def test_customer_create_duplicate_email_blocked(self):
        response = self.client.post(reverse('customer_create'), {
            'name': 'Copy Cat', 'company': '',
            'email': 'rahim@example.com', 'phone': '01766666666',
            'address': '', 'status': 'lead', 'source': 'website'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            Customer.objects.filter(
                email='rahim@example.com').count(), 1)

    def test_customer_with_deals_cannot_be_deleted(self):
        response = self.client.post(
            reverse('customer_delete', args=[self.customer.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Customer.objects.filter(pk=self.customer.pk).exists())

    def test_contact_list_and_detail_return_200(self):
        self.assertEqual(
            self.client.get(reverse('contact_list')).status_code,
            200)
        contact = Contact.objects.first()
        self.assertEqual(
            self.client.get(
                reverse('contact_detail',
                        args=[contact.pk])).status_code, 200)

    def test_deal_list_returns_200(self):
        response = self.client.get(reverse('deal_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Annual supply contract')

    def test_deal_list_stage_filter(self):
        make_deal(customer=self.customer, title='Won deal',
                  stage='won')
        response = self.client.get(
            reverse('deal_list'), {'stage': 'won'})
        self.assertContains(response, 'Won deal')
        self.assertNotContains(response, 'Annual supply contract')

    def test_deal_detail_returns_200(self):
        response = self.client.get(
            reverse('deal_detail', args=[self.deal.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Annual supply contract')
        self.assertContains(response, 'Introductory call')

    def test_deal_create_via_post(self):
        response = self.client.post(reverse('deal_create'), {
            'customer': self.customer.pk,
            'title': 'New fabric order',
            'value': '250000.00', 'stage': 'qualified',
            'probability': 30,
            'expected_close_date': (
                timezone.localdate() + timedelta(days=15)
            ).isoformat()})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Deal.objects.filter(
            title='New fabric order').exists())

    def test_deal_close_via_post(self):
        response = self.client.post(
            reverse('deal_close', args=[self.deal.pk, 'won']))
        self.assertEqual(response.status_code, 302)
        self.deal.refresh_from_db()
        self.assertEqual(self.deal.stage, 'won')
        self.assertIsNotNone(self.deal.closed_at)

    def test_closed_deal_edit_via_post_blocked(self):
        self.deal.stage = 'won'
        self.deal.save()
        response = self.client.post(
            reverse('deal_update', args=[self.deal.pk]), {
                'customer': self.customer.pk,
                'title': 'Changed title',
                'value': '500000.00', 'stage': 'won',
                'probability': 50,
                'expected_close_date': (
                    timezone.localdate() + timedelta(days=30)
                ).isoformat()})
        self.assertEqual(response.status_code, 200)
        self.deal.refresh_from_db()
        self.assertEqual(self.deal.title,
                         'Annual supply contract')

    def test_closed_deal_delete_blocked(self):
        self.deal.stage = 'lost'
        self.deal.save()
        response = self.client.post(
            reverse('deal_delete', args=[self.deal.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Deal.objects.filter(pk=self.deal.pk).exists())

    def test_interaction_list_returns_200(self):
        response = self.client.get(reverse('interaction_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Introductory call')

    def test_interaction_create_via_post(self):
        response = self.client.post(
            reverse('interaction_create'), {
                'customer': self.customer.pk, 'deal': '',
                'interaction_type': 'email',
                'subject': 'Sent quotation', 'notes': '',
                'interaction_date': (
                    timezone.now() - timedelta(hours=1)
                ).strftime('%Y-%m-%dT%H:%M'),
                'follow_up_date': (
                    timezone.localdate() + timedelta(days=3)
                ).isoformat()})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Interaction.objects.filter(
            subject='Sent quotation').exists())

    def test_interaction_post_past_follow_up_blocked(self):
        response = self.client.post(
            reverse('interaction_create'), {
                'customer': self.customer.pk, 'deal': '',
                'interaction_type': 'call',
                'subject': 'Bad follow-up', 'notes': '',
                'interaction_date': (
                    timezone.now() - timedelta(hours=1)
                ).strftime('%Y-%m-%dT%H:%M'),
                'follow_up_date': (
                    timezone.localdate() - timedelta(days=1)
                ).isoformat()})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Interaction.objects.filter(
            subject='Bad follow-up').exists())

    def test_follow_up_list_returns_200(self):
        response = self.client.get(reverse('follow_up_list'))
        self.assertEqual(response.status_code, 200)

    def test_admin_pages_return_200(self):
        self.client.force_login(self.admin)
        for url_name in ('admin:crm_customer_changelist',
                         'admin:crm_contact_changelist',
                         'admin:crm_deal_changelist',
                         'admin:crm_interaction_changelist'):
            response = self.client.get(reverse(url_name))
            self.assertEqual(response.status_code, 200)
        response = self.client.get(
            reverse('admin:crm_deal_change',
                    args=[self.deal.pk]))
        self.assertEqual(response.status_code, 200)
