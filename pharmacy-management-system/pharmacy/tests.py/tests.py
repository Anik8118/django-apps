"""Tests for the Pharmacy Management System."""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import (Customer, Medicine, MedicineCategory, Sale,
                     SaleItem, Supplier)


def make_category(name='Painkillers'):
    category, _ = MedicineCategory.objects.get_or_create(name=name)
    return category


def make_supplier(name='Square Pharmaceuticals'):
    supplier, _ = Supplier.objects.get_or_create(
        name=name, defaults={'phone': '01700000000'})
    return supplier


def make_medicine(name='Napa', stock=50, price='25.00', days_to_expiry=365,
                  threshold=10, category=None, supplier=None,
                  generic_name='Paracetamol'):
    return Medicine.objects.create(
        name=name, generic_name=generic_name,
        category=category or make_category(),
        supplier=supplier or make_supplier(),
        manufacturer='Beximco', price=Decimal(price),
        stock_quantity=stock, low_stock_threshold=threshold,
        expiry_date=timezone.localdate() + timedelta(
            days=days_to_expiry))


def make_customer():
    return Customer.objects.create(
        first_name='Rahim', last_name='Uddin', phone='01800000000')


def make_sale(customer=None):
    return Sale.objects.create(customer=customer)


class MedicineModelTests(TestCase):
    def test_negative_price_rejected(self):
        with self.assertRaises(ValidationError):
            make_medicine(price='-5.00')

    def test_negative_stock_rejected(self):
        with self.assertRaises(ValidationError):
            Medicine.objects.create(
                name='Bad', generic_name='Bad',
                category=make_category(), price=Decimal('10.00'),
                stock_quantity=-1,
                expiry_date=timezone.localdate()
                + timedelta(days=100))

    def test_is_expired_and_days_to_expiry(self):
        med = make_medicine(days_to_expiry=-5)
        self.assertTrue(med.is_expired)
        self.assertEqual(med.days_to_expiry, -5)
        self.assertEqual(med.stock_status, 'Expired')

    def test_is_expiring_soon_within_30_days(self):
        soon = make_medicine(name='Soon', days_to_expiry=10)
        far = make_medicine(name='Far', days_to_expiry=200)
        self.assertTrue(soon.is_expiring_soon)
        self.assertFalse(far.is_expiring_soon)
        self.assertFalse(soon.is_expired)

    def test_low_stock_and_out_of_stock(self):
        low = make_medicine(name='Low', stock=5, threshold=10)
        self.assertTrue(low.is_low_stock)
        self.assertEqual(low.stock_status, 'Low stock')
        out = make_medicine(name='Out', stock=0)
        self.assertTrue(out.is_out_of_stock)
        self.assertFalse(out.is_low_stock)
        self.assertEqual(out.stock_status, 'Out of stock')
        ok = make_medicine(name='Ok', stock=50, threshold=10)
        self.assertFalse(ok.is_low_stock)
        self.assertEqual(ok.stock_status, 'In stock')

    def test_stock_value(self):
        med = make_medicine(stock=10, price='25.00')
        self.assertEqual(med.stock_value, Decimal('250.00'))


class SaleRuleTests(TestCase):
    def test_selling_reduces_stock(self):
        med = make_medicine(stock=50)
        sale = make_sale()
        SaleItem.objects.create(sale=sale, medicine=med, quantity=5)
        med.refresh_from_db()
        self.assertEqual(med.stock_quantity, 45)

    def test_selling_more_than_stock_is_blocked(self):
        med = make_medicine(stock=3)
        sale = make_sale()
        with self.assertRaises(ValidationError):
            SaleItem.objects.create(
                sale=sale, medicine=med, quantity=4)
        med.refresh_from_db()
        self.assertEqual(med.stock_quantity, 3)

    def test_stock_never_goes_below_zero(self):
        med = make_medicine(stock=2)
        sale = make_sale()
        SaleItem.objects.create(sale=sale, medicine=med, quantity=2)
        med.refresh_from_db()
        self.assertEqual(med.stock_quantity, 0)
        with self.assertRaises(ValidationError):
            SaleItem.objects.create(
                sale=sale, medicine=med, quantity=1)
        med.refresh_from_db()
        self.assertEqual(med.stock_quantity, 0)

    def test_selling_expired_medicine_is_blocked(self):
        med = make_medicine(days_to_expiry=-1)
        sale = make_sale()
        with self.assertRaises(ValidationError):
            SaleItem.objects.create(
                sale=sale, medicine=med, quantity=1)
        med.refresh_from_db()
        self.assertEqual(med.stock_quantity, 50)

    def test_selling_medicine_on_its_expiry_day_is_allowed(self):
        # The expiry date is the last day the medicine may be sold;
        # it counts as expired only from the next day.
        med = make_medicine(days_to_expiry=0)
        sale = make_sale()
        SaleItem.objects.create(sale=sale, medicine=med, quantity=1)
        med.refresh_from_db()
        self.assertEqual(med.stock_quantity, 49)

    def test_cancelling_sale_restores_stock(self):
        med = make_medicine(stock=50)
        sale = make_sale()
        SaleItem.objects.create(sale=sale, medicine=med, quantity=10)
        med.refresh_from_db()
        self.assertEqual(med.stock_quantity, 40)
        sale.cancel()
        med.refresh_from_db()
        self.assertEqual(med.stock_quantity, 50)
        self.assertEqual(sale.status, 'cancelled')

    def test_cancelling_twice_is_blocked(self):
        sale = make_sale()
        sale.cancel()
        with self.assertRaises(ValidationError):
            sale.cancel()

    def test_removing_item_restores_stock(self):
        med = make_medicine(stock=50)
        sale = make_sale()
        item = SaleItem.objects.create(
            sale=sale, medicine=med, quantity=8)
        med.refresh_from_db()
        self.assertEqual(med.stock_quantity, 42)
        item.delete()
        med.refresh_from_db()
        self.assertEqual(med.stock_quantity, 50)

    def test_editing_item_quantity_adjusts_stock(self):
        med = make_medicine(stock=50)
        sale = make_sale()
        item = SaleItem.objects.create(
            sale=sale, medicine=med, quantity=5)
        med.refresh_from_db()
        self.assertEqual(med.stock_quantity, 45)
        item.quantity = 8
        item.save()
        med.refresh_from_db()
        self.assertEqual(med.stock_quantity, 42)
        item.quantity = 2
        item.save()
        med.refresh_from_db()
        self.assertEqual(med.stock_quantity, 48)

    def test_editing_item_above_available_stock_is_blocked(self):
        med = make_medicine(stock=5)
        sale = make_sale()
        item = SaleItem.objects.create(
            sale=sale, medicine=med, quantity=5)
        med.refresh_from_db()
        self.assertEqual(med.stock_quantity, 0)
        item.quantity = 6
        with self.assertRaises(ValidationError):
            item.save()
        med.refresh_from_db()
        self.assertEqual(med.stock_quantity, 0)

    def test_unit_price_is_snapshot_of_medicine_price(self):
        med = make_medicine(price='25.00')
        sale = make_sale()
        item = SaleItem.objects.create(
            sale=sale, medicine=med, quantity=2)
        self.assertEqual(item.unit_price, Decimal('25.00'))
        self.assertEqual(item.line_total, Decimal('50.00'))
        med.price = Decimal('30.00')
        med.save()
        item.refresh_from_db()
        self.assertEqual(item.line_total, Decimal('50.00'))

    def test_sale_total_and_customer_spending(self):
        customer = make_customer()
        med1 = make_medicine(name='A', stock=50, price='25.00')
        med2 = make_medicine(name='B', stock=50, price='100.00')
        sale = make_sale(customer)
        SaleItem.objects.create(sale=sale, medicine=med1, quantity=2)
        SaleItem.objects.create(sale=sale, medicine=med2, quantity=1)
        self.assertEqual(sale.total_amount, Decimal('150.00'))
        self.assertEqual(sale.total_items, 3)
        customer.refresh_from_db()
        self.assertEqual(customer.total_spent, Decimal('150.00'))
        sale.cancel()
        customer.refresh_from_db()
        self.assertEqual(customer.total_spent, Decimal('0.00'))
        self.assertEqual(customer.purchase_count, 0)

    def test_walk_in_sale_has_no_customer(self):
        sale = make_sale()
        self.assertIsNone(sale.customer)
        self.assertIn('Walk-in', str(sale))


class PageTests(TestCase):
    def setUp(self):
        self.category = make_category()
        self.supplier = make_supplier()
        self.medicine = make_medicine(category=self.category,
                                      supplier=self.supplier)
        self.customer = make_customer()
        self.sale = make_sale(self.customer)
        SaleItem.objects.create(
            sale=self.sale, medicine=self.medicine, quantity=2)

    def test_dashboard_returns_200(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Pharmacy at a Glance')
        self.assertContains(response, 'Total Medicines')
        self.assertContains(response, 'Revenue Today')

    def test_list_pages_return_200(self):
        for name in ('category_list', 'supplier_list',
                     'medicine_list', 'customer_list', 'sale_list'):
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)

    def test_detail_pages_return_200(self):
        for name, pk in (
                ('supplier_detail', self.supplier.pk),
                ('medicine_detail', self.medicine.pk),
                ('customer_detail', self.customer.pk),
                ('sale_detail', self.sale.pk)):
            with self.subTest(page=name):
                response = self.client.get(reverse(name, args=[pk]))
                self.assertEqual(response.status_code, 200)

    def test_form_pages_return_200(self):
        for name in ('category_create', 'supplier_create',
                     'medicine_create', 'customer_create',
                     'sale_create'):
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
        response = self.client.get(reverse(
            'sale_item_create', args=[self.sale.pk]))
        self.assertEqual(response.status_code, 200)

    def test_medicine_search_and_filters(self):
        make_medicine(name='Aspirin', generic_name='Aspirin',
                      category=self.category,
                      supplier=self.supplier)
        response = self.client.get(reverse('medicine_list'),
                                   {'q': 'aspirin'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Aspirin')
        self.assertNotContains(response, 'Napa')
        response = self.client.get(reverse('medicine_list'),
                                   {'stock': 'low_stock'})
        self.assertEqual(response.status_code, 200)
        low = make_medicine(name='LowMed', stock=2,
                            category=self.category,
                            supplier=self.supplier)
        response = self.client.get(reverse('medicine_list'),
                                   {'stock': 'low_stock'})
        self.assertContains(response, 'LowMed')
        response = self.client.get(reverse('medicine_list'),
                                   {'category': self.category.pk})
        self.assertEqual(response.status_code, 200)

    def test_dashboard_shows_low_stock_and_expiring_warnings(self):
        make_medicine(name='AlmostOut', stock=2,
                      category=self.category,
                      supplier=self.supplier)
        make_medicine(name='SoonOut', days_to_expiry=5,
                      category=self.category,
                      supplier=self.supplier)
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'AlmostOut')
        self.assertContains(response, 'SoonOut')

    def test_create_medicine_via_post(self):
        response = self.client.post(reverse('medicine_create'), {
            'name': 'Ceevit', 'generic_name': 'Vitamin C',
            'category': self.category.pk,
            'supplier': self.supplier.pk,
            'manufacturer': 'Square', 'price': '15.00',
            'stock_quantity': 100, 'low_stock_threshold': 10,
            'expiry_date': (timezone.localdate()
                            + timedelta(days=365)).isoformat(),
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Medicine.objects.filter(
            name='Ceevit').exists())

    def test_add_item_to_sale_via_post_reduces_stock(self):
        response = self.client.post(reverse(
            'sale_item_create', args=[self.sale.pk]), {
            'medicine': self.medicine.pk, 'quantity': 3,
        })
        self.assertEqual(response.status_code, 302)
        self.medicine.refresh_from_db()
        self.assertEqual(self.medicine.stock_quantity, 45)

    def test_add_expired_item_via_post_is_rejected(self):
        expired = make_medicine(name='OldMed', days_to_expiry=-10)
        response = self.client.post(reverse(
            'sale_item_create', args=[self.sale.pk]), {
            'medicine': expired.pk, 'quantity': 1,
        })
        self.assertEqual(response.status_code, 200)
        expired.refresh_from_db()
        self.assertEqual(expired.stock_quantity, 50)
        self.assertFalse(SaleItem.objects.filter(
            medicine=expired).exists())

    def test_cancel_sale_via_post_restores_stock(self):
        response = self.client.post(reverse(
            'sale_cancel', args=[self.sale.pk]))
        self.assertEqual(response.status_code, 302)
        self.medicine.refresh_from_db()
        self.assertEqual(self.medicine.stock_quantity, 50)
        self.sale.refresh_from_db()
        self.assertEqual(self.sale.status, 'cancelled')

    def test_admin_pages_return_200(self):
        User.objects.create_superuser(
            'admin', 'admin@example.com', 'password123')
        self.client.login(username='admin', password='password123')
        for url in ('/admin/', '/admin/pharmacy/medicine/',
                    '/admin/pharmacy/sale/',
                    '/admin/pharmacy/medicinecategory/',
                    '/admin/pharmacy/supplier/',
                    '/admin/pharmacy/customer/',
                    '/admin/pharmacy/saleitem/'):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
