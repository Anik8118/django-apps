"""Tests for the Restaurant Management System."""
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.urls import reverse

from .models import MenuCategory, MenuItem, Order, OrderItem, Table


def make_item(category, **kwargs):
    defaults = {
        'name': 'Chicken Biryani',
        'price': Decimal('320'),
        'description': 'Fragrant basmati rice with chicken',
        'available': True,
    }
    defaults.update(kwargs)
    return MenuItem.objects.create(category=category, **defaults)


class RestaurantModelTests(TestCase):
    def setUp(self):
        self.main = MenuCategory.objects.create(
            name='Main Course', description='Hearty mains')
        self.drinks = MenuCategory.objects.create(name='Drinks')
        self.biryani = make_item(self.main)
        self.kebab = make_item(
            self.main, name='Beef Kebab', price=Decimal('450'))
        self.lassi = make_item(
            self.drinks, name='Sweet Lassi', price=Decimal('120'),
            available=False)
        self.table1 = Table.objects.create(number=1, seats=4)
        self.table2 = Table.objects.create(
            number=2, seats=2, status='reserved')

    def test_category_and_item_str_and_counts(self):
        self.assertEqual(str(self.main), 'Main Course')
        self.assertEqual(str(self.biryani), 'Chicken Biryani (৳320)')
        self.assertEqual(self.main.item_count, 2)
        self.assertEqual(self.drinks.item_count, 1)

    def test_negative_price_rejected(self):
        bad = MenuItem(
            name='Bad', category=self.main, price=Decimal('-50'))
        with self.assertRaises(ValidationError):
            bad.full_clean()

    def test_zero_seats_rejected(self):
        bad = Table(number=9, seats=0)
        with self.assertRaises(ValidationError):
            bad.full_clean()

    def test_category_delete_is_protected(self):
        with self.assertRaises(ProtectedError):
            self.main.delete()

    def test_order_total_is_auto_calculated(self):
        order = Order.objects.create(table=self.table1)
        OrderItem.objects.create(
            order=order, menu_item=self.biryani, quantity=2)
        OrderItem.objects.create(
            order=order, menu_item=self.kebab, quantity=1)
        order.refresh_from_db()
        self.assertEqual(order.total, Decimal('1090'))
        self.assertEqual(order.item_count, 3)

    def test_unavailable_item_cannot_be_ordered(self):
        order = Order.objects.create(table=self.table1)
        with self.assertRaises(ValidationError):
            OrderItem.objects.create(
                order=order, menu_item=self.lassi, quantity=1)
        self.assertEqual(order.order_items.count(), 0)

    def test_unit_price_is_snapshotted(self):
        order = Order.objects.create(table=self.table1)
        line = OrderItem.objects.create(
            order=order, menu_item=self.biryani, quantity=1)
        self.biryani.price = Decimal('380')
        self.biryani.save()
        line.refresh_from_db()
        self.assertEqual(line.unit_price, Decimal('320'))
        self.assertEqual(line.line_total, Decimal('320'))

    def test_new_order_occupies_table_and_payment_frees_it(self):
        order = Order.objects.create(table=self.table1)
        self.table1.refresh_from_db()
        self.assertEqual(self.table1.status, 'occupied')
        self.assertTrue(self.table1.has_active_order)
        order.status = 'paid'
        order.save()
        self.table1.refresh_from_db()
        self.assertEqual(self.table1.status, 'free')
        self.assertFalse(self.table1.has_active_order)

    def test_table_with_active_order_cannot_be_deleted(self):
        Order.objects.create(table=self.table1)
        with self.assertRaises(ProtectedError):
            self.table1.delete()


class RestaurantViewTests(TestCase):
    def setUp(self):
        self.main = MenuCategory.objects.create(name='Main Course')
        self.drinks = MenuCategory.objects.create(name='Drinks')
        self.biryani = make_item(self.main)
        self.kebab = make_item(
            self.main, name='Beef Kebab', price=Decimal('450'))
        self.lassi = make_item(
            self.drinks, name='Sweet Lassi', price=Decimal('120'),
            available=False)
        self.table1 = Table.objects.create(number=1, seats=4)
        self.table2 = Table.objects.create(number=2, seats=2)
        self.order = Order.objects.create(table=self.table1)
        OrderItem.objects.create(
            order=self.order, menu_item=self.biryani, quantity=2)
        self.paid_order = Order.objects.create(
            table=self.table2, status='paid')
        OrderItem.objects.create(
            order=self.paid_order, menu_item=self.kebab, quantity=1)
        self.admin = User.objects.create_superuser(
            'admin', 'admin@example.com', 'password123')

    def test_dashboard_shows_today_orders_revenue_and_tables(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['todays_order_count'], 2)
        self.assertEqual(response.context['todays_revenue'],
                         Decimal('450'))
        self.assertEqual(response.context['active_order_count'], 1)
        self.assertEqual(response.context['free_table_count'], 1)
        self.assertEqual(response.context['occupied_table_count'], 1)
        popular = {p['menu_item__name']: p['total_ordered']
                   for p in response.context['popular_items']}
        self.assertEqual(popular['Chicken Biryani'], 2)
        self.assertEqual(popular['Beef Kebab'], 1)

    def test_menu_search_and_filters(self):
        response = self.client.get(reverse('menu_list'), {'q': 'Kebab'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['items']), 1)
        response = self.client.get(
            reverse('menu_list'), {'category': self.drinks.pk})
        self.assertEqual(len(response.context['items']), 1)
        response = self.client.get(
            reverse('menu_list'), {'available': 'no'})
        self.assertEqual(len(response.context['items']), 1)
        self.assertEqual(response.context['items'][0].name, 'Sweet Lassi')

    def test_menu_item_crud(self):
        create = self.client.post(reverse('menu_item_create'), {
            'name': 'Chicken Curry', 'category': self.main.pk,
            'price': '280', 'description': 'Spicy curry',
            'available': 'on'})
        self.assertEqual(create.status_code, 302)
        item = MenuItem.objects.get(name='Chicken Curry')
        update = self.client.post(
            reverse('menu_item_update', args=[item.pk]), {
                'name': 'Chicken Curry', 'category': self.main.pk,
                'price': '300', 'description': 'Spicy curry',
                'available': 'on'})
        self.assertEqual(update.status_code, 302)
        item.refresh_from_db()
        self.assertEqual(item.price, Decimal('300'))
        delete = self.client.post(
            reverse('menu_item_delete', args=[item.pk]))
        self.assertEqual(delete.status_code, 302)
        self.assertFalse(MenuItem.objects.filter(pk=item.pk).exists())

    def test_category_delete_blocked_with_items(self):
        delete = self.client.post(
            reverse('category_delete', args=[self.main.pk]))
        self.assertEqual(delete.status_code, 302)
        self.assertTrue(MenuCategory.objects.filter(
            pk=self.main.pk).exists())
        empty = MenuCategory.objects.create(name='Desserts')
        delete = self.client.post(
            reverse('category_delete', args=[empty.pk]))
        self.assertEqual(delete.status_code, 302)
        self.assertFalse(MenuCategory.objects.filter(
            pk=empty.pk).exists())

    def test_table_crud_and_active_order_delete_block(self):
        create = self.client.post(reverse('table_create'), {
            'number': '5', 'seats': '6', 'status': 'free'})
        self.assertEqual(create.status_code, 302)
        table = Table.objects.get(number=5)
        delete = self.client.post(
            reverse('table_delete', args=[table.pk]))
        self.assertEqual(delete.status_code, 302)
        self.assertFalse(Table.objects.filter(pk=table.pk).exists())
        # Table 1 has an active order: delete must be refused.
        delete = self.client.post(
            reverse('table_delete', args=[self.table1.pk]))
        self.assertEqual(delete.status_code, 302)
        self.assertTrue(Table.objects.filter(
            pk=self.table1.pk).exists())

    def test_order_detail_add_item_and_total(self):
        response = self.client.get(
            reverse('order_detail', args=[self.order.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Chicken Biryani')
        self.assertContains(response, '৳640')
        add = self.client.post(
            reverse('order_detail', args=[self.order.pk]), {
                'menu_item': self.kebab.pk, 'quantity': '1'})
        self.assertEqual(add.status_code, 302)
        self.order.refresh_from_db()
        self.assertEqual(self.order.total, Decimal('1090'))
        # Unavailable dish cannot be added from the form.
        bad = self.client.post(
            reverse('order_detail', args=[self.order.pk]), {
                'menu_item': self.lassi.pk, 'quantity': '1'})
        self.assertEqual(bad.status_code, 200)
        self.order.refresh_from_db()
        self.assertEqual(self.order.total, Decimal('1090'))

    def test_closed_order_rejects_new_items(self):
        add = self.client.post(
            reverse('order_detail', args=[self.paid_order.pk]), {
                'menu_item': self.biryani.pk, 'quantity': '1'})
        self.assertEqual(add.status_code, 302)
        self.paid_order.refresh_from_db()
        self.assertEqual(self.paid_order.total, Decimal('450'))

    def test_order_list_filter_and_pages(self):
        response = self.client.get(
            reverse('order_list'), {'status': 'paid'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['orders']), 1)
        response = self.client.get(
            reverse('order_list'), {'table': self.table1.pk})
        self.assertEqual(len(response.context['orders']), 1)
        for name in ('menu_list', 'category_list', 'table_list',
                     'order_list'):
            self.assertEqual(
                self.client.get(reverse(name)).status_code, 200)

    def test_admin_pages_available(self):
        self.client.force_login(self.admin)
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 200)
        response = self.client.get('/admin/restaurant/menuitem/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Chicken Biryani')
        response = self.client.get('/admin/restaurant/order/')
        self.assertEqual(response.status_code, 200)
