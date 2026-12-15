"""Tests for the Inventory Management System."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .models import Category, Product, StockMovement, Supplier


class InventoryModelTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Electronics')
        self.supplier = Supplier.objects.create(name='Tech Supply Co.')
        self.product = Product.objects.create(
            sku='INV-001', name='Wireless Mouse', category=self.category,
            supplier=self.supplier, unit_price=Decimal('850.00'),
            quantity_in_stock=10, reorder_level=5)

    def test_stock_value(self):
        self.assertEqual(self.product.stock_value, Decimal('8500.00'))

    def test_low_stock_flag(self):
        self.assertFalse(self.product.is_low_stock)
        self.product.quantity_in_stock = 5
        self.assertTrue(self.product.is_low_stock)

    def test_unit_price_must_be_positive(self):
        self.product.unit_price = Decimal('0')
        with self.assertRaises(ValidationError):
            self.product.full_clean()

    def test_stock_in_increases_stock(self):
        StockMovement.objects.create(
            product=self.product, movement_type='in', quantity=5)
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity_in_stock, 15)

    def test_stock_out_decreases_stock(self):
        StockMovement.objects.create(
            product=self.product, movement_type='out', quantity=4)
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity_in_stock, 6)

    def test_stock_out_more_than_available_is_rejected(self):
        with self.assertRaises(ValidationError):
            StockMovement.objects.create(
                product=self.product, movement_type='out', quantity=99)

    def test_adjustment_sets_stock(self):
        StockMovement.objects.create(
            product=self.product, movement_type='adjustment', quantity=3)
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity_in_stock, 3)

    def test_category_protected_delete(self):
        from django.db.models import ProtectedError
        with self.assertRaises(ProtectedError):
            self.category.delete()


class InventoryViewTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Groceries')
        self.product = Product.objects.create(
            sku='INV-100', name='Basmati Rice 5kg', category=self.category,
            unit_price=Decimal('650.00'), quantity_in_stock=2,
            reorder_level=5)

    def test_dashboard_returns_200(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Low Stock')

    def test_product_list_returns_200(self):
        response = self.client.get(reverse('product_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Basmati Rice 5kg')

    def test_product_search(self):
        response = self.client.get(reverse('product_list'), {'q': 'Basmati'})
        self.assertContains(response, 'Basmati Rice 5kg')
        response = self.client.get(reverse('product_list'), {'q': 'Nope'})
        self.assertNotContains(response, 'Basmati Rice 5kg')

    def test_low_stock_filter(self):
        response = self.client.get(reverse('product_list'),
                                   {'low_stock': '1'})
        self.assertContains(response, 'Basmati Rice 5kg')

    def test_product_detail_returns_200(self):
        response = self.client.get(
            reverse('product_detail', args=[self.product.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'INV-100')

    def test_category_and_supplier_lists_return_200(self):
        self.assertEqual(
            self.client.get(reverse('category_list')).status_code, 200)
        self.assertEqual(
            self.client.get(reverse('supplier_list')).status_code, 200)
        self.assertEqual(
            self.client.get(reverse('movement_list')).status_code, 200)

    def test_add_product_via_post(self):
        response = self.client.post(reverse('product_add'), {
            'sku': 'INV-101', 'name': 'Sugar 1kg',
            'category': self.category.pk, 'unit_price': '120.00',
            'quantity_in_stock': '20', 'reorder_level': '5',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Product.objects.filter(sku='INV-101').exists())
