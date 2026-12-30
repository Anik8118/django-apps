"""Tests for the Food Delivery Management System."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import Client, TestCase
from django.urls import reverse

from .models import (Category, Customer, DeliveryPartner,
                     MenuItem, Order, OrderItem, Restaurant)


def make_restaurant(name='Kacchi Bhai', fee='50.00'):
    return Restaurant.objects.create(
        name=name, cuisine='Bangladeshi',
        address='Dhanmondi, Dhaka', phone='01700000001',
        email='info@kacchi.example', rating=Decimal('4.50'),
        delivery_fee=Decimal(fee),
        min_order_amount=Decimal('200.00'))


def make_category(restaurant, name='Main Course'):
    return Category.objects.create(
        name=name, restaurant=restaurant,
        description='Main dishes')


def make_menu_item(restaurant, category, name='Kacchi Biryani',
                   price='250.00', available=True):
    return MenuItem.objects.create(
        name=name, restaurant=restaurant, category=category,
        price=Decimal(price), is_available=available)


def make_customer(name='Anik Hasan',
                  email='anik@example.com'):
    return Customer.objects.create(
        name=name, phone='01700000002', email=email,
        address='House 1, Road 2, Dhanmondi', area='Dhanmondi')


def make_partner(name='Rahim Uddin'):
    return DeliveryPartner.objects.create(
        name=name, phone='01700000003', vehicle_type='Bike',
        vehicle_number='DHK-1234')


def make_order(customer, restaurant, fee='50.00'):
    return Order.objects.create(
        customer=customer, restaurant=restaurant,
        delivery_address='House 1, Road 2, Dhanmondi',
        delivery_fee=Decimal(fee))


def make_order_with_items(customer=None, restaurant=None,
                          partner=None):
    restaurant = restaurant or make_restaurant()
    category, _ = Category.objects.get_or_create(
        restaurant=restaurant, name='Main Course',
        defaults={'description': 'Main dishes'})
    item1 = make_menu_item(restaurant, category,
                           price='250.00')
    item2 = make_menu_item(restaurant, category,
                           name='Borhani', price='60.00')
    customer = customer or make_customer()
    order = make_order(customer, restaurant)
    if partner is not None:
        order.delivery_partner = partner
        order.save()
    OrderItem.objects.create(order=order, menu_item=item1,
                             quantity=2)
    OrderItem.objects.create(order=order, menu_item=item2,
                             quantity=3)
    return order, item1, item2


class RestaurantModelTests(TestCase):
    def test_str_returns_name(self):
        restaurant = make_restaurant()
        self.assertEqual(str(restaurant), 'Kacchi Bhai')

    def test_defaults(self):
        restaurant = Restaurant.objects.create(
            name='New Place', cuisine='Chinese',
            phone='01700000009')
        self.assertTrue(restaurant.is_open)
        self.assertEqual(restaurant.delivery_fee,
                         Decimal('0.00'))
        self.assertEqual(restaurant.rating, Decimal('0.00'))

    def test_rating_above_five_blocked(self):
        restaurant = Restaurant(
            name='Bad Rating', cuisine='Thai',
            phone='01700000009', rating=Decimal('5.50'))
        with self.assertRaises(ValidationError):
            restaurant.save()

    def test_negative_delivery_fee_blocked(self):
        restaurant = Restaurant(
            name='Bad Fee', cuisine='Thai',
            phone='01700000009',
            delivery_fee=Decimal('-10.00'))
        with self.assertRaises(ValidationError):
            restaurant.save()

    def test_get_absolute_url(self):
        restaurant = make_restaurant()
        self.assertEqual(
            restaurant.get_absolute_url(),
            reverse('delivery:restaurant_detail',
                    args=[restaurant.pk]))


class CategoryModelTests(TestCase):
    def test_str_returns_name_and_restaurant(self):
        restaurant = make_restaurant()
        category = make_category(restaurant)
        self.assertEqual(str(category),
                         'Main Course (Kacchi Bhai)')

    def test_duplicate_name_per_restaurant_blocked(self):
        restaurant = make_restaurant()
        make_category(restaurant, 'Starters')
        with self.assertRaises(ValidationError):
            Category.objects.create(
                name='Starters', restaurant=restaurant)

    def test_same_name_in_different_restaurant_ok(self):
        first = make_restaurant()
        second = make_restaurant('Pizza Hut', fee='80.00')
        make_category(first, 'Starters')
        category = Category.objects.create(
            name='Starters', restaurant=second)
        self.assertEqual(category.restaurant, second)


class MenuItemModelTests(TestCase):
    def test_str_returns_name_and_restaurant(self):
        restaurant = make_restaurant()
        category = make_category(restaurant)
        item = make_menu_item(restaurant, category)
        self.assertEqual(str(item),
                         'Kacchi Biryani — Kacchi Bhai')

    def test_negative_price_blocked(self):
        restaurant = make_restaurant()
        category = make_category(restaurant)
        item = MenuItem(
            name='Bad Dish', restaurant=restaurant,
            category=category, price=Decimal('-50.00'))
        with self.assertRaises(ValidationError):
            item.save()

    def test_zero_price_blocked(self):
        restaurant = make_restaurant()
        category = make_category(restaurant)
        item = MenuItem(
            name='Free Dish', restaurant=restaurant,
            category=category, price=Decimal('0.00'))
        with self.assertRaises(ValidationError):
            item.save()

    def test_defaults(self):
        restaurant = make_restaurant()
        category = make_category(restaurant)
        item = make_menu_item(restaurant, category)
        self.assertTrue(item.is_available)
        self.assertFalse(item.is_veg)
        self.assertEqual(item.preparation_time_minutes, 20)


class CustomerModelTests(TestCase):
    def test_str_returns_name(self):
        customer = make_customer()
        self.assertEqual(str(customer), 'Anik Hasan')

    def test_duplicate_email_blocked(self):
        make_customer()
        with self.assertRaises(ValidationError):
            Customer.objects.create(
                name='Someone Else', phone='01700000004',
                email='anik@example.com')


class DeliveryPartnerModelTests(TestCase):
    def test_str_returns_name(self):
        partner = make_partner()
        self.assertEqual(str(partner), 'Rahim Uddin')

    def test_defaults(self):
        partner = make_partner()
        self.assertTrue(partner.is_available)
        self.assertTrue(partner.is_active)
        self.assertEqual(partner.total_deliveries, 0)


class OrderModelTests(TestCase):
    def test_items_total(self):
        order, _, _ = make_order_with_items()
        self.assertEqual(order.items_total, Decimal('680.00'))

    def test_total_amount_includes_delivery_fee(self):
        order, _, _ = make_order_with_items()
        self.assertEqual(order.total_amount, Decimal('730.00'))

    def test_empty_order_total_is_delivery_fee(self):
        order = make_order(make_customer(), make_restaurant())
        self.assertEqual(order.items_total, Decimal('0.00'))
        self.assertEqual(order.total_amount, Decimal('50.00'))

    def test_negative_delivery_fee_blocked(self):
        order = Order(
            customer=make_customer(),
            restaurant=make_restaurant(),
            delivery_address='Somewhere',
            delivery_fee=Decimal('-5.00'))
        with self.assertRaises(ValidationError):
            order.save()

    def test_default_status_is_placed(self):
        order = make_order(make_customer(), make_restaurant())
        self.assertEqual(order.status, 'Placed')

    def test_can_cancel_placed_order(self):
        order = make_order(make_customer(), make_restaurant())
        self.assertTrue(order.can_cancel())

    def test_cannot_cancel_delivered_order(self):
        order = make_order(make_customer(), make_restaurant())
        order.status = 'Delivered'
        order.save()
        self.assertFalse(order.can_cancel())

    def test_cannot_cancel_cancelled_order(self):
        order = make_order(make_customer(), make_restaurant())
        order.status = 'Cancelled'
        order.save()
        self.assertFalse(order.can_cancel())

    def test_next_status_follows_flow(self):
        order = make_order(make_customer(), make_restaurant())
        self.assertEqual(order.next_status(), 'Confirmed')
        order.status = 'Out for Delivery'
        order.save()
        self.assertEqual(order.next_status(), 'Delivered')

    def test_next_status_none_when_delivered(self):
        order = make_order(make_customer(), make_restaurant())
        order.status = 'Delivered'
        order.save()
        self.assertIsNone(order.next_status())
        self.assertFalse(order.can_advance())


class OrderItemModelTests(TestCase):
    def test_line_total(self):
        order, item, _ = make_order_with_items()
        line = order.items.get(menu_item=item)
        self.assertEqual(line.line_total, Decimal('500.00'))

    def test_unit_price_copied_from_menu_item(self):
        restaurant = make_restaurant()
        category = make_category(restaurant)
        dish = make_menu_item(restaurant, category,
                              price='320.00')
        order = make_order(make_customer(), restaurant)
        line = OrderItem.objects.create(
            order=order, menu_item=dish, quantity=1)
        self.assertEqual(line.unit_price, Decimal('320.00'))

    def test_quantity_zero_blocked(self):
        restaurant = make_restaurant()
        category = make_category(restaurant)
        dish = make_menu_item(restaurant, category)
        order = make_order(make_customer(), restaurant)
        line = OrderItem(order=order, menu_item=dish,
                         quantity=0)
        with self.assertRaises(ValidationError):
            line.save()

    def test_item_from_other_restaurant_blocked(self):
        first = make_restaurant()
        second = make_restaurant('Pizza Hut', fee='80.00')
        category = make_category(second)
        dish = make_menu_item(second, category)
        order = make_order(make_customer(), first)
        line = OrderItem(order=order, menu_item=dish,
                         quantity=1)
        with self.assertRaises(ValidationError):
            line.save()

    def test_str_mentions_order(self):
        order, item, _ = make_order_with_items()
        line = order.items.get(menu_item=item)
        self.assertIn(f'Order #{order.pk}', str(line))


class OrderFlowViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.partner = make_partner()
        self.order, _, _ = make_order_with_items(
            partner=self.partner)

    def test_advance_status_moves_forward(self):
        url = reverse('delivery:order_update_status',
                      args=[self.order.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'Confirmed')

    def test_advance_through_full_flow(self):
        url = reverse('delivery:order_update_status',
                      args=[self.order.pk])
        for expected in ('Confirmed', 'Preparing',
                         'Out for Delivery', 'Delivered'):
            self.client.post(url)
            self.order.refresh_from_db()
            self.assertEqual(self.order.status, expected)

    def test_advance_delivered_order_blocked(self):
        self.order.status = 'Delivered'
        self.order.save()
        url = reverse('delivery:order_update_status',
                      args=[self.order.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'Delivered')

    def test_total_deliveries_increments_on_delivery(self):
        url = reverse('delivery:order_update_status',
                      args=[self.order.pk])
        for _ in range(4):
            self.client.post(url)
        self.partner.refresh_from_db()
        self.assertEqual(self.partner.total_deliveries, 1)

    def test_cancel_order_works(self):
        url = reverse('delivery:order_cancel',
                      args=[self.order.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'Cancelled')

    def test_cancel_delivered_order_blocked(self):
        self.order.status = 'Delivered'
        self.order.save()
        url = reverse('delivery:order_cancel',
                      args=[self.order.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'Delivered')

    def test_assign_partner(self):
        partner = make_partner('Karim Mia')
        self.order.delivery_partner = None
        self.order.save()
        url = reverse('delivery:order_assign_partner',
                      args=[self.order.pk])
        response = self.client.post(
            url, {'delivery_partner': partner.pk})
        self.assertEqual(response.status_code, 302)
        self.order.refresh_from_db()
        self.assertEqual(self.order.delivery_partner, partner)

    def test_delete_only_cancelled_order(self):
        url = reverse('delivery:order_delete',
                      args=[self.order.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Order.objects.filter(pk=self.order.pk).exists())
        self.order.status = 'Cancelled'
        self.order.save()
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            Order.objects.filter(pk=self.order.pk).exists())


class PageViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.restaurant = make_restaurant()
        self.category = make_category(self.restaurant)
        self.dish = make_menu_item(
            self.restaurant, self.category)
        self.customer = make_customer()
        self.partner = make_partner()
        self.order, _, _ = make_order_with_items(
            customer=self.customer, restaurant=self.restaurant)

    def test_dashboard_returns_200(self):
        response = self.client.get(
            reverse('delivery:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Kacchi Bhai')

    def test_restaurant_list_returns_200(self):
        response = self.client.get(
            reverse('delivery:restaurant_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Kacchi Bhai')

    def test_restaurant_detail_returns_200(self):
        response = self.client.get(reverse(
            'delivery:restaurant_detail',
            args=[self.restaurant.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Kacchi Biryani')

    def test_restaurant_create(self):
        url = reverse('delivery:restaurant_create')
        response = self.client.post(url, {
            'name': 'Burger King BD', 'cuisine': 'Fast Food',
            'address': 'Uttara', 'phone': '01700000005',
            'email': '', 'rating': '4.00', 'is_open': 'on',
            'opening_time': '10:00', 'closing_time': '23:00',
            'delivery_fee': '40.00',
            'min_order_amount': '150.00'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Restaurant.objects.filter(
            name='Burger King BD').exists())

    def test_menuitem_list_returns_200(self):
        response = self.client.get(
            reverse('delivery:menuitem_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Kacchi Biryani')

    def test_menuitem_create(self):
        url = reverse('delivery:menuitem_create')
        response = self.client.post(url, {
            'name': 'Chicken Fry', 'restaurant': self.restaurant.pk,
            'category': self.category.pk, 'price': '180.00',
            'description': '', 'is_available': 'on',
            'preparation_time_minutes': 15})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(MenuItem.objects.filter(
            name='Chicken Fry').exists())

    def test_customer_list_returns_200(self):
        response = self.client.get(
            reverse('delivery:customer_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Anik Hasan')

    def test_customer_create(self):
        url = reverse('delivery:customer_create')
        response = self.client.post(url, {
            'name': 'Sara Ahmed', 'phone': '01700000006',
            'email': 'sara@example.com',
            'address': 'Banani', 'area': 'Banani'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Customer.objects.filter(
            email='sara@example.com').exists())

    def test_partner_list_returns_200(self):
        response = self.client.get(
            reverse('delivery:partner_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Rahim Uddin')

    def test_partner_create(self):
        url = reverse('delivery:partner_create')
        response = self.client.post(url, {
            'name': 'Jamal Hossain', 'phone': '01700000007',
            'vehicle_type': 'Cycle', 'vehicle_number': '',
            'is_available': 'on', 'is_active': 'on'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(DeliveryPartner.objects.filter(
            name='Jamal Hossain').exists())

    def test_order_list_returns_200(self):
        response = self.client.get(
            reverse('delivery:order_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'Order #{self.order.pk}')

    def test_order_detail_returns_200(self):
        response = self.client.get(reverse(
            'delivery:order_detail', args=[self.order.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Kacchi Biryani')

    def test_order_create_with_formset(self):
        url = reverse('delivery:order_create')
        response = self.client.post(url, {
            'customer': self.customer.pk,
            'restaurant': self.restaurant.pk,
            'delivery_address': 'House 1, Dhanmondi',
            'notes': '',
            'items-TOTAL_FORMS': '3',
            'items-INITIAL_FORMS': '0',
            'items-MIN_NUM_FORMS': '0',
            'items-MAX_NUM_FORMS': '1000',
            'items-0-menu_item': self.dish.pk,
            'items-0-quantity': '2',
            'items-1-menu_item': '',
            'items-1-quantity': '',
            'items-2-menu_item': '',
            'items-2-quantity': '',
        })
        self.assertEqual(response.status_code, 302)
        order = Order.objects.latest('pk')
        self.assertEqual(order.items.count(), 1)
        self.assertEqual(order.delivery_fee, Decimal('50.00'))
        self.assertEqual(order.total_amount, Decimal('550.00'))

    def test_order_create_blocks_unavailable_item(self):
        self.dish.is_available = False
        self.dish.save()
        url = reverse('delivery:order_create')
        response = self.client.post(url, {
            'customer': self.customer.pk,
            'restaurant': self.restaurant.pk,
            'delivery_address': 'House 1, Dhanmondi',
            'notes': '',
            'items-TOTAL_FORMS': '3',
            'items-INITIAL_FORMS': '0',
            'items-MIN_NUM_FORMS': '0',
            'items-MAX_NUM_FORMS': '1000',
            'items-0-menu_item': self.dish.pk,
            'items-0-quantity': '1',
            'items-1-menu_item': '',
            'items-1-quantity': '',
            'items-2-menu_item': '',
            'items-2-quantity': '',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Order.objects.count(), 1)

    def test_order_create_blocks_other_restaurant_item(self):
        other = make_restaurant('Pizza Hut', fee='80.00')
        other_category = make_category(other)
        other_dish = make_menu_item(other, other_category,
                                    name='Pizza')
        url = reverse('delivery:order_create')
        response = self.client.post(url, {
            'customer': self.customer.pk,
            'restaurant': self.restaurant.pk,
            'delivery_address': 'House 1, Dhanmondi',
            'notes': '',
            'items-TOTAL_FORMS': '3',
            'items-INITIAL_FORMS': '0',
            'items-MIN_NUM_FORMS': '0',
            'items-MAX_NUM_FORMS': '1000',
            'items-0-menu_item': other_dish.pk,
            'items-0-quantity': '1',
            'items-1-menu_item': '',
            'items-1-quantity': '',
            'items-2-menu_item': '',
            'items-2-quantity': '',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Order.objects.count(), 1)

    def test_restaurant_toggle_open(self):
        url = reverse('delivery:restaurant_toggle_open',
                      args=[self.restaurant.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.restaurant.refresh_from_db()
        self.assertFalse(self.restaurant.is_open)

    def test_menuitem_toggle_availability(self):
        url = reverse('delivery:menuitem_toggle',
                      args=[self.dish.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.dish.refresh_from_db()
        self.assertFalse(self.dish.is_available)
