"""Tests for the E-commerce Product Management System."""
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

from .models import Category, Customer, Order, OrderItem, Product


def make_category(name='Electronics'):
    return Category.objects.get_or_create(name=name)[0]


def make_product(category=None, name='Wireless Mouse', sku='ELEC-0001',
                 price=Decimal('850.00'), stock=10, active=True):
    return Product.objects.create(
        name=name, category=category or make_category(), sku=sku,
        price=price, stock_quantity=stock, is_active=active)


def make_customer(first_name='Karim', email='karim@example.com'):
    customer, _ = Customer.objects.get_or_create(
        email=email,
        defaults={'first_name': first_name, 'last_name': 'Uddin',
                  'phone': '01800000000'})
    return customer


def make_order(customer=None, status='pending'):
    return Order.objects.create(
        customer=customer or make_customer(), status=status)


def make_order_item(order=None, product=None, quantity=2,
                    unit_price=None):
    if product is None:
        product = Product.objects.filter(sku='ELEC-0001').first()
        if product is None:
            product = make_product()
    return OrderItem.objects.create(
        order=order or make_order(), product=product, quantity=quantity,
        unit_price=unit_price if unit_price is not None else product.price)


class CategoryModelTests(TestCase):
    def test_str_returns_name(self):
        self.assertEqual(str(make_category()), 'Electronics')

    def test_name_must_be_unique(self):
        make_category()
        with self.assertRaises(IntegrityError):
            Category.objects.create(name='Electronics')

    def test_product_count_property(self):
        category = make_category()
        make_product(category=category)
        make_product(category=category, name='Keyboard',
                     sku='ELEC-0002')
        self.assertEqual(category.product_count, 2)


class ProductModelTests(TestCase):
    def test_str_includes_name_and_sku(self):
        self.assertEqual(str(make_product()),
                         'Wireless Mouse (ELEC-0001)')

    def test_negative_price_is_rejected(self):
        product = Product(name='Bad', category=make_category(),
                          sku='BAD-0001', price=Decimal('-10.00'),
                          stock_quantity=5)
        with self.assertRaises(ValidationError):
            product.full_clean()

    def test_negative_stock_is_rejected(self):
        product = Product(name='Bad', category=make_category(),
                          sku='BAD-0002', price=Decimal('10.00'),
                          stock_quantity=-1)
        with self.assertRaises(ValidationError):
            product.full_clean()

    def test_sku_must_be_unique(self):
        make_product()
        with self.assertRaises(ValidationError):
            Product.objects.create(
                name='Copy', category=make_category(), sku='ELEC-0001',
                price=Decimal('100.00'), stock_quantity=1)

    def test_low_stock_status(self):
        product = make_product(stock=3)
        self.assertTrue(product.is_low_stock)
        self.assertEqual(product.stock_status, 'low')
        product.stock_quantity = 20
        product.save()
        self.assertFalse(product.is_low_stock)
        self.assertEqual(product.stock_status, 'in')

    def test_out_of_stock_status(self):
        product = make_product(stock=0)
        self.assertTrue(product.is_out_of_stock)
        self.assertEqual(product.stock_status, 'out')


class CustomerModelTests(TestCase):
    def test_str_returns_full_name(self):
        self.assertEqual(str(make_customer()), 'Karim Uddin')

    def test_email_must_be_unique(self):
        make_customer()
        with self.assertRaises(ValidationError):
            Customer.objects.create(
                first_name='Other', last_name='Person',
                email='karim@example.com', phone='01900000000')

    def test_total_spent_excludes_cancelled_orders(self):
        customer = make_customer()
        make_order_item(order=make_order(customer=customer))
        cancelled = make_order(customer=customer)
        make_order_item(order=cancelled)
        cancelled.cancel()
        self.assertEqual(customer.total_spent, Decimal('1700.00'))
        self.assertEqual(customer.order_count, 2)


class OrderModelTests(TestCase):
    def test_total_sums_item_subtotals(self):
        order = make_order()
        product1 = make_product()
        product2 = make_product(name='Keyboard', sku='ELEC-0002',
                                price=Decimal('1200.00'))
        make_order_item(order=order, product=product1, quantity=2)
        make_order_item(order=order, product=product2, quantity=3)
        self.assertEqual(order.total, Decimal('5300.00'))

    def test_item_count_sums_quantities(self):
        order = make_order()
        make_order_item(order=order, quantity=2)
        make_order_item(order=order, quantity=3)
        self.assertEqual(order.item_count, 5)

    def test_cancel_restores_stock(self):
        product = make_product(stock=10)
        order = make_order()
        make_order_item(order=order, product=product, quantity=3)
        product.refresh_from_db()
        self.assertEqual(product.stock_quantity, 7)
        order.cancel()
        product.refresh_from_db()
        self.assertEqual(product.stock_quantity, 10)
        self.assertEqual(order.status, 'cancelled')

    def test_cancel_shipped_order_is_rejected(self):
        order = make_order()
        order.status = 'shipped'
        order.save()
        with self.assertRaises(ValidationError):
            order.cancel()

    def test_cancelled_order_cannot_be_reopened(self):
        order = make_order()
        order.cancel()
        order.status = 'pending'
        with self.assertRaises(ValidationError):
            order.save()

    def test_status_change_to_cancelled_via_save_restores_stock(self):
        product = make_product(stock=10)
        order = make_order()
        make_order_item(order=order, product=product, quantity=4)
        order.status = 'cancelled'
        order.save()
        product.refresh_from_db()
        self.assertEqual(product.stock_quantity, 10)


class OrderItemModelTests(TestCase):
    def test_creating_item_reduces_stock(self):
        product = make_product(stock=10)
        make_order_item(product=product, quantity=2)
        product.refresh_from_db()
        self.assertEqual(product.stock_quantity, 8)

    def test_overselling_is_rejected(self):
        product = make_product(stock=2)
        item = OrderItem(order=make_order(), product=product,
                         quantity=5, unit_price=product.price)
        with self.assertRaises(ValidationError):
            item.full_clean()

    def test_overselling_on_save_is_rejected(self):
        product = make_product(stock=2)
        with self.assertRaises(ValidationError):
            OrderItem.objects.create(
                order=make_order(), product=product, quantity=5,
                unit_price=product.price)
        product.refresh_from_db()
        self.assertEqual(product.stock_quantity, 2)

    def test_increasing_quantity_reduces_stock_further(self):
        product = make_product(stock=10)
        item = make_order_item(product=product, quantity=2)
        item.quantity = 4
        item.save()
        product.refresh_from_db()
        self.assertEqual(product.stock_quantity, 6)

    def test_decreasing_quantity_returns_stock(self):
        product = make_product(stock=10)
        item = make_order_item(product=product, quantity=2)
        item.quantity = 1
        item.save()
        product.refresh_from_db()
        self.assertEqual(product.stock_quantity, 9)

    def test_deleting_item_returns_stock(self):
        product = make_product(stock=10)
        item = make_order_item(product=product, quantity=2)
        item.delete()
        product.refresh_from_db()
        self.assertEqual(product.stock_quantity, 10)

    def test_unit_price_defaults_to_product_price(self):
        product = make_product(price=Decimal('850.00'))
        item = OrderItem.objects.create(
            order=make_order(), product=product, quantity=1)
        self.assertEqual(item.unit_price, Decimal('850.00'))
        self.assertEqual(item.subtotal, Decimal('850.00'))

    def test_item_cannot_be_added_to_cancelled_order(self):
        order = make_order()
        order.cancel()
        item = OrderItem(order=order, product=make_product(),
                         quantity=1, unit_price=Decimal('850.00'))
        with self.assertRaises(ValidationError):
            item.full_clean()


class PageTests(TestCase):
    def setUp(self):
        self.category = make_category()
        self.product = make_product(category=self.category)
        self.customer = make_customer()
        self.order = make_order(customer=self.customer)
        self.item = make_order_item(order=self.order,
                                    product=self.product)

    def test_dashboard_returns_200_and_shows_totals(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Total Revenue')
        self.assertContains(response, 'Electronics')
        self.assertContains(response, 'Karim Uddin')

    def test_category_list_returns_200(self):
        response = self.client.get(reverse('category_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Electronics')

    def test_product_list_returns_200(self):
        response = self.client.get(reverse('product_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Wireless Mouse')
        self.assertContains(response, 'ELEC-0001')

    def test_product_detail_returns_200(self):
        response = self.client.get(
            reverse('product_detail', args=[self.product.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Wireless Mouse')
        self.assertContains(response, 'Order #')

    def test_product_search_filters_results(self):
        response = self.client.get(reverse('product_list'),
                                   {'q': 'Mouse'})
        self.assertContains(response, 'Wireless Mouse')
        response = self.client.get(reverse('product_list'),
                                   {'q': 'Nobody'})
        self.assertNotContains(response, 'Wireless Mouse')

    def test_product_stock_filter(self):
        response = self.client.get(reverse('product_list'),
                                   {'stock': 'out'})
        self.assertNotContains(response, 'Wireless Mouse')
        response = self.client.get(reverse('product_list'),
                                   {'stock': 'in'})
        self.assertContains(response, 'Wireless Mouse')

    def test_customer_list_and_detail_return_200(self):
        response = self.client.get(reverse('customer_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Karim Uddin')
        response = self.client.get(
            reverse('customer_detail', args=[self.customer.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'karim@example.com')

    def test_order_list_and_detail_return_200(self):
        response = self.client.get(reverse('order_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'Order #{self.order.pk}')
        response = self.client.get(
            reverse('order_detail', args=[self.order.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Wireless Mouse')
        self.assertContains(response, '1700.00')

    def test_order_status_filter(self):
        response = self.client.get(reverse('order_list'),
                                   {'status': 'delivered'})
        self.assertNotContains(response, f'Order #{self.order.pk}')
        response = self.client.get(reverse('order_list'),
                                   {'status': 'pending'})
        self.assertContains(response, f'Order #{self.order.pk}')


class CrudFlowTests(TestCase):
    def setUp(self):
        self.category = make_category()
        self.product = make_product(category=self.category)
        self.customer = make_customer()

    def test_create_product_via_form(self):
        response = self.client.post(reverse('product_create'), {
            'name': 'Keyboard', 'category': self.category.pk,
            'sku': 'ELEC-0002', 'price': '1200.00',
            'stock_quantity': '15', 'description': '',
            'image_url': '', 'is_active': 'on'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Product.objects.filter(sku='ELEC-0002').exists())

    def test_create_order_via_form_reduces_stock(self):
        response = self.client.post(reverse('order_create'), {
            'customer': self.customer.pk, 'status': 'pending',
            'notes': '',
            'items-TOTAL_FORMS': '3', 'items-INITIAL_FORMS': '0',
            'items-MIN_NUM_FORMS': '0', 'items-MAX_NUM_FORMS': '1000',
            'items-0-product': self.product.pk, 'items-0-quantity': '2',
            'items-0-unit_price': '',
            'items-1-product': '', 'items-1-quantity': '',
            'items-1-unit_price': '',
            'items-2-product': '', 'items-2-quantity': '',
            'items-2-unit_price': ''})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Order.objects.count(), 1)
        order = Order.objects.first()
        self.assertEqual(order.total, Decimal('1700.00'))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 8)

    def test_overselling_order_via_form_is_rejected(self):
        response = self.client.post(reverse('order_create'), {
            'customer': self.customer.pk, 'status': 'pending',
            'notes': '',
            'items-TOTAL_FORMS': '3', 'items-INITIAL_FORMS': '0',
            'items-MIN_NUM_FORMS': '0', 'items-MAX_NUM_FORMS': '1000',
            'items-0-product': self.product.pk, 'items-0-quantity': '50',
            'items-0-unit_price': '',
            'items-1-product': '', 'items-1-quantity': '',
            'items-1-unit_price': '',
            'items-2-product': '', 'items-2-quantity': '',
            'items-2-unit_price': ''})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Order.objects.count(), 0)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 10)

    def test_cancel_order_via_post_restores_stock(self):
        order = make_order(customer=self.customer)
        make_order_item(order=order, product=self.product, quantity=3)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 7)
        response = self.client.post(
            reverse('order_cancel', args=[order.pk]))
        self.assertEqual(response.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.status, 'cancelled')
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 10)

    def test_delete_order_via_post_returns_stock(self):
        order = make_order(customer=self.customer)
        make_order_item(order=order, product=self.product, quantity=2)
        response = self.client.post(
            reverse('order_delete', args=[order.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Order.objects.count(), 0)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 10)

    def test_category_with_products_cannot_be_deleted(self):
        response = self.client.post(
            reverse('category_delete', args=[self.category.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Category.objects.filter(pk=self.category.pk).exists())


class AdminTests(TestCase):
    def test_admin_pages_load(self):
        User.objects.create_superuser(
            'admin', 'admin@example.com', 'password123')
        self.client.login(username='admin', password='password123')
        for url_name in ('admin:store_category_changelist',
                         'admin:store_product_changelist',
                         'admin:store_customer_changelist',
                         'admin:store_order_changelist',
                         'admin:store_orderitem_changelist'):
            response = self.client.get(reverse(url_name))
            self.assertEqual(response.status_code, 200, url_name)
