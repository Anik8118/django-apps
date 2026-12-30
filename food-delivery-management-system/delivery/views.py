"""Views for the Food Delivery Management System."""
from decimal import Decimal

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (AssignPartnerForm, CategoryForm,
                    CustomerForm, DeliveryPartnerForm,
                    MenuItemForm, OrderForm, OrderItemFormSet,
                    RestaurantForm)
from .models import (Category, Customer, DeliveryPartner,
                     MenuItem, Order, Restaurant)


def dashboard(request):
    """Home page: totals, today's orders and revenue, and
    recent activity."""
    today = timezone.localdate()
    restaurants = Restaurant.objects.all()
    menu_items = MenuItem.objects.select_related(
        'restaurant', 'category')
    customers = Customer.objects.all()
    partners = DeliveryPartner.objects.all()
    orders = Order.objects.select_related(
        'customer', 'restaurant', 'delivery_partner')
    todays_orders = orders.filter(order_date__date=today)
    todays_revenue = sum(
        (order.total_amount for order in todays_orders
         if order.status != 'Cancelled'),
        Decimal('0.00'))
    context = {
        'total_restaurants': restaurants.count(),
        'open_restaurants': restaurants.filter(
            is_open=True).count(),
        'total_menu_items': menu_items.count(),
        'available_menu_items': menu_items.filter(
            is_available=True).count(),
        'total_customers': customers.count(),
        'total_partners': partners.count(),
        'available_partners': partners.filter(
            is_available=True, is_active=True).count(),
        'total_orders': orders.count(),
        'orders_today': todays_orders.count(),
        'today_revenue': todays_revenue,
        'orders_by_status': [
            (label, orders.filter(status=value).count())
            for value, label in Order.STATUS_CHOICES],
        'open_restaurant_list': restaurants.filter(
            is_open=True)[:5],
        'recent_orders': orders.order_by('-order_date')[:5],
        'today': today,
    }
    return render(request, 'delivery/dashboard.html', context)


# ---- Restaurants -------------------------------------------------

def restaurant_list(request):
    query = request.GET.get('q', '').strip()
    cuisine = request.GET.get('cuisine', '')
    restaurants = Restaurant.objects.all()
    if query:
        restaurants = restaurants.filter(
            Q(name__icontains=query)
            | Q(address__icontains=query)
            | Q(phone__icontains=query))
    if cuisine in dict(Restaurant.CUISINE_CHOICES):
        restaurants = restaurants.filter(cuisine=cuisine)
    context = {
        'restaurants': restaurants,
        'query': query,
        'cuisine_choices': Restaurant.CUISINE_CHOICES,
        'cuisine_filter': cuisine,
    }
    return render(request, 'delivery/restaurant_list.html',
                  context)


def restaurant_detail(request, pk):
    restaurant = get_object_or_404(Restaurant, pk=pk)
    context = {
        'restaurant': restaurant,
        'categories': restaurant.categories.prefetch_related(
            'items').all(),
        'menu_items': restaurant.menu_items.select_related(
            'category').all(),
        'orders': restaurant.orders.select_related(
            'customer').order_by('-order_date')[:10],
    }
    return render(request, 'delivery/restaurant_detail.html',
                  context)


def restaurant_create(request):
    form = RestaurantForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        restaurant = form.save()
        messages.success(
            request,
            f'Restaurant "{restaurant.name}" added.')
        return redirect(restaurant)
    return render(request, 'delivery/restaurant_form.html',
                  {'form': form, 'title': 'Add Restaurant'})


def restaurant_update(request, pk):
    restaurant = get_object_or_404(Restaurant, pk=pk)
    form = RestaurantForm(request.POST or None,
                          instance=restaurant)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request,
            f'Restaurant "{restaurant.name}" updated.')
        return redirect(restaurant)
    return render(request, 'delivery/restaurant_form.html',
                  {'form': form,
                   'title': f'Edit Restaurant '
                            f'"{restaurant.name}"'})


def restaurant_delete(request, pk):
    restaurant = get_object_or_404(Restaurant, pk=pk)
    if request.method == 'POST':
        name = str(restaurant)
        restaurant.delete()
        messages.success(
            request, f'Restaurant "{name}" deleted.')
        return redirect('delivery:restaurant_list')
    return render(request,
                  'delivery/restaurant_confirm_delete.html',
                  {'restaurant': restaurant})


def restaurant_toggle_open(request, pk):
    restaurant = get_object_or_404(Restaurant, pk=pk)
    if request.method == 'POST':
        restaurant.is_open = not restaurant.is_open
        restaurant.save()
        state = 'open' if restaurant.is_open else 'closed'
        messages.success(
            request,
            f'Restaurant "{restaurant.name}" is now {state}.')
    return redirect(restaurant)


# ---- Categories --------------------------------------------------

def category_create(request, restaurant_pk):
    restaurant = get_object_or_404(Restaurant, pk=restaurant_pk)
    form = CategoryForm(request.POST or None,
                        restaurant=restaurant)
    if request.method == 'POST' and form.is_valid():
        try:
            category = form.save()
        except ValidationError as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(
                request,
                f'Category "{category.name}" added to '
                f'"{restaurant.name}".')
            return redirect(restaurant)
    return render(request, 'delivery/category_form.html',
                  {'form': form,
                   'title': f'Add Category to '
                            f'"{restaurant.name}"',
                   'restaurant': restaurant})


def category_update(request, pk):
    category = get_object_or_404(Category, pk=pk)
    form = CategoryForm(request.POST or None, instance=category)
    if request.method == 'POST' and form.is_valid():
        try:
            form.save()
        except ValidationError as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(
                request,
                f'Category "{category.name}" updated.')
            return redirect(category.restaurant)
    return render(request, 'delivery/category_form.html',
                  {'form': form,
                   'title': f'Edit Category "{category.name}"',
                   'restaurant': category.restaurant})


def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    restaurant = category.restaurant
    if request.method == 'POST':
        name = str(category)
        category.delete()
        messages.success(
            request, f'Category "{name}" deleted.')
        return redirect(restaurant)
    return render(request,
                  'delivery/category_confirm_delete.html',
                  {'category': category})


# ---- Menu items --------------------------------------------------

def menuitem_list(request):
    query = request.GET.get('q', '').strip()
    restaurant_id = request.GET.get('restaurant', '')
    availability = request.GET.get('available', '')
    items = MenuItem.objects.select_related(
        'restaurant', 'category')
    if query:
        items = items.filter(
            Q(name__icontains=query)
            | Q(restaurant__name__icontains=query)
            | Q(category__name__icontains=query))
    if restaurant_id:
        items = items.filter(restaurant_id=restaurant_id)
    if availability == 'yes':
        items = items.filter(is_available=True)
    elif availability == 'no':
        items = items.filter(is_available=False)
    context = {
        'menu_items': items,
        'query': query,
        'restaurants': Restaurant.objects.all(),
        'restaurant_filter': restaurant_id,
        'availability_filter': availability,
    }
    return render(request, 'delivery/menuitem_list.html',
                  context)


def menuitem_create(request):
    form = MenuItemForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            item = form.save()
        except ValidationError as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(
                request, f'Menu item "{item.name}" added.')
            return redirect('delivery:menuitem_list')
    return render(request, 'delivery/menuitem_form.html',
                  {'form': form, 'title': 'Add Menu Item'})


def menuitem_update(request, pk):
    item = get_object_or_404(MenuItem, pk=pk)
    form = MenuItemForm(request.POST or None, instance=item)
    if request.method == 'POST' and form.is_valid():
        try:
            form.save()
        except ValidationError as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(
                request, f'Menu item "{item.name}" updated.')
            return redirect('delivery:menuitem_list')
    return render(request, 'delivery/menuitem_form.html',
                  {'form': form,
                   'title': f'Edit Menu Item "{item.name}"'})


def menuitem_delete(request, pk):
    item = get_object_or_404(MenuItem, pk=pk)
    if request.method == 'POST':
        name = str(item)
        item.delete()
        messages.success(
            request, f'Menu item "{name}" deleted.')
        return redirect('delivery:menuitem_list')
    return render(request,
                  'delivery/menuitem_confirm_delete.html',
                  {'menu_item': item})


def menuitem_toggle(request, pk):
    item = get_object_or_404(MenuItem, pk=pk)
    if request.method == 'POST':
        item.is_available = not item.is_available
        item.save()
        state = ('available' if item.is_available
                 else 'unavailable')
        messages.success(
            request,
            f'Menu item "{item.name}" is now {state}.')
    return redirect('delivery:menuitem_list')


# ---- Customers ---------------------------------------------------

def customer_list(request):
    query = request.GET.get('q', '').strip()
    customers = Customer.objects.all()
    if query:
        customers = customers.filter(
            Q(name__icontains=query)
            | Q(email__icontains=query)
            | Q(phone__icontains=query)
            | Q(area__icontains=query))
    context = {'customers': customers, 'query': query}
    return render(request, 'delivery/customer_list.html',
                  context)


def customer_detail(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    context = {
        'customer': customer,
        'orders': customer.orders.select_related(
            'restaurant').order_by('-order_date'),
    }
    return render(request, 'delivery/customer_detail.html',
                  context)


def customer_create(request):
    form = CustomerForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        customer = form.save()
        messages.success(
            request, f'Customer "{customer.name}" registered.')
        return redirect(customer)
    return render(request, 'delivery/customer_form.html',
                  {'form': form, 'title': 'Register Customer'})


def customer_update(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    form = CustomerForm(request.POST or None, instance=customer)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request, f'Customer "{customer.name}" updated.')
        return redirect(customer)
    return render(request, 'delivery/customer_form.html',
                  {'form': form,
                   'title': f'Edit Customer "{customer.name}"'})


def customer_delete(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == 'POST':
        name = str(customer)
        customer.delete()
        messages.success(
            request, f'Customer "{name}" deleted.')
        return redirect('delivery:customer_list')
    return render(request,
                  'delivery/customer_confirm_delete.html',
                  {'customer': customer})


# ---- Delivery partners -------------------------------------------

def partner_list(request):
    query = request.GET.get('q', '').strip()
    vehicle = request.GET.get('vehicle', '')
    partners = DeliveryPartner.objects.all()
    if query:
        partners = partners.filter(
            Q(name__icontains=query)
            | Q(phone__icontains=query)
            | Q(vehicle_number__icontains=query))
    if vehicle in dict(DeliveryPartner.VEHICLE_CHOICES):
        partners = partners.filter(vehicle_type=vehicle)
    context = {
        'partners': partners,
        'query': query,
        'vehicle_choices': DeliveryPartner.VEHICLE_CHOICES,
        'vehicle_filter': vehicle,
    }
    return render(request, 'delivery/partner_list.html', context)


def partner_create(request):
    form = DeliveryPartnerForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        partner = form.save()
        messages.success(
            request,
            f'Delivery partner "{partner.name}" added.')
        return redirect('delivery:partner_list')
    return render(request, 'delivery/partner_form.html',
                  {'form': form, 'title': 'Add Delivery Partner'})


def partner_update(request, pk):
    partner = get_object_or_404(DeliveryPartner, pk=pk)
    form = DeliveryPartnerForm(request.POST or None,
                               instance=partner)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request,
            f'Delivery partner "{partner.name}" updated.')
        return redirect('delivery:partner_list')
    return render(request, 'delivery/partner_form.html',
                  {'form': form,
                   'title': f'Edit Delivery Partner '
                            f'"{partner.name}"'})


def partner_delete(request, pk):
    partner = get_object_or_404(DeliveryPartner, pk=pk)
    if request.method == 'POST':
        name = str(partner)
        partner.delete()
        messages.success(
            request, f'Delivery partner "{name}" deleted.')
        return redirect('delivery:partner_list')
    return render(request,
                  'delivery/partner_confirm_delete.html',
                  {'partner': partner})


def partner_toggle(request, pk):
    partner = get_object_or_404(DeliveryPartner, pk=pk)
    if request.method == 'POST':
        partner.is_available = not partner.is_available
        partner.save()
        state = ('available' if partner.is_available
                 else 'unavailable')
        messages.success(
            request,
            f'Delivery partner "{partner.name}" is now '
            f'{state}.')
    return redirect('delivery:partner_list')


# ---- Orders ------------------------------------------------------

def order_list(request):
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    orders = Order.objects.select_related(
        'customer', 'restaurant', 'delivery_partner')
    if query:
        orders = orders.filter(
            Q(customer__name__icontains=query)
            | Q(restaurant__name__icontains=query)
            | Q(delivery_address__icontains=query))
    if status in dict(Order.STATUS_CHOICES):
        orders = orders.filter(status=status)
    context = {
        'orders': orders,
        'query': query,
        'status_choices': Order.STATUS_CHOICES,
        'status_filter': status,
    }
    return render(request, 'delivery/order_list.html', context)


def order_detail(request, pk):
    order = get_object_or_404(
        Order.objects.select_related(
            'customer', 'restaurant', 'delivery_partner'),
        pk=pk)
    context = {
        'order': order,
        'items': order.items.select_related('menu_item').all(),
    }
    return render(request, 'delivery/order_detail.html',
                  context)


def order_create(request):
    form = OrderForm(request.POST or None)
    formset = OrderItemFormSet(request.POST or None)
    formset_error = None
    if request.method == 'POST':
        if form.is_valid():
            order = form.save(commit=False)
            # Delivery fee comes from the restaurant.
            order.delivery_fee = order.restaurant.delivery_fee
            # Bind the items to this order before validating
            # them, so each item can be checked against the
            # order's restaurant.
            formset.instance = order
            if formset.is_valid():
                chosen = [f for f in formset.forms
                          if f.cleaned_data
                          and not f.cleaned_data.get('DELETE')
                          and f.cleaned_data.get('menu_item')]
                if not chosen:
                    formset_error = (
                        'Add at least one menu item to the order.')
                else:
                    try:
                        order.save()
                        formset.save()
                    except ValidationError as exc:
                        form.add_error(None, str(exc))
                    else:
                        messages.success(
                            request,
                            f'Order #{order.pk} placed for '
                            f'"{order.customer.name}".')
                        return redirect(order)
    return render(request, 'delivery/order_form.html',
                  {'form': form, 'formset': formset,
                   'formset_error': formset_error,
                   'title': 'Place an Order'})


def order_update_status(request, pk):
    """Advance the order one step in the status flow."""
    order = get_object_or_404(Order, pk=pk)
    next_status = order.next_status()
    if request.method == 'POST':
        if next_status is None:
            messages.error(
                request,
                f'Order #{order.pk} is {order.status} and '
                f'cannot move forward.')
            return redirect(order)
        order.status = next_status
        order.save()
        if (next_status == 'Delivered'
                and order.delivery_partner is not None):
            partner = order.delivery_partner
            partner.total_deliveries += 1
            partner.save()
        messages.success(
            request,
            f'Order #{order.pk} moved to {next_status}.')
        return redirect(order)
    return render(request, 'delivery/order_confirm_status.html',
                  {'order': order, 'next_status': next_status})


def order_assign_partner(request, pk):
    order = get_object_or_404(Order, pk=pk)
    form = AssignPartnerForm(request.POST or None,
                             instance=order)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request,
            f'Delivery partner assigned to Order #{order.pk}.')
        return redirect(order)
    return render(request, 'delivery/order_assign.html',
                  {'form': form, 'order': order,
                   'title': f'Assign Delivery Partner — '
                            f'Order #{order.pk}'})


def order_cancel(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == 'POST':
        if not order.can_cancel():
            messages.error(
                request,
                f'Order #{order.pk} is {order.status} and '
                f'cannot be cancelled.')
            return redirect(order)
        order.status = 'Cancelled'
        order.save()
        messages.success(
            request, f'Order #{order.pk} cancelled.')
        return redirect(order)
    return render(request, 'delivery/order_confirm_cancel.html',
                  {'order': order})


def order_delete(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == 'POST':
        if order.status != 'Cancelled':
            messages.error(
                request,
                f'Only a cancelled order can be deleted — '
                f'Order #{order.pk} is {order.status}.')
            return redirect(order)
        order.delete()
        messages.success(
            request, f'Order #{pk} deleted.')
        return redirect('delivery:order_list')
    return render(request, 'delivery/order_confirm_delete.html',
                  {'order': order})
