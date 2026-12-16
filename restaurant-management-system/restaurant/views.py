"""Views for the Restaurant Management System."""
from decimal import Decimal

from django.contrib import messages
from django.db.models import Count, Q, Sum
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (MenuCategoryForm, MenuItemForm, OrderForm,
                    OrderItemForm, TableForm)
from .models import (ACTIVE_ORDER_STATUSES, MenuCategory, MenuItem,
                     Order, OrderItem, Table)


def dashboard(request):
    """Home page: today's orders and revenue, table status counts,
    active orders and the most popular dishes."""
    today = timezone.localdate()
    todays_orders = Order.objects.filter(created_at__date=today)
    todays_paid = todays_orders.filter(status='paid')
    revenue = Decimal('0')
    for order in todays_paid.prefetch_related('order_items'):
        revenue += order.total
    popular = (OrderItem.objects
               .filter(order__status__in=ACTIVE_ORDER_STATUSES + ('paid',))
               .values('menu_item__name')
               .annotate(total_ordered=Sum('quantity'))
               .order_by('-total_ordered')[:5])
    context = {
        'todays_order_count': todays_orders.count(),
        'todays_revenue': revenue,
        'active_order_count': Order.objects.filter(
            status__in=ACTIVE_ORDER_STATUSES).count(),
        'free_table_count': Table.objects.filter(status='free').count(),
        'occupied_table_count': Table.objects.filter(
            status='occupied').count(),
        'reserved_table_count': Table.objects.filter(
            status='reserved').count(),
        'total_tables': Table.objects.count(),
        'active_orders': Order.objects.filter(
            status__in=ACTIVE_ORDER_STATUSES).select_related('table')[:10],
        'popular_items': popular,
        'recent_orders': Order.objects.select_related('table')[:10],
    }
    return render(request, 'restaurant/dashboard.html', context)


# ---- Menu items -------------------------------------------------

def menu_list(request):
    """The full menu: search by name, filter by category or
    availability."""
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '')
    available = request.GET.get('available', '')
    items = MenuItem.objects.select_related('category')
    if query:
        items = items.filter(
            Q(name__icontains=query) | Q(description__icontains=query))
    if category_id:
        items = items.filter(category_id=category_id)
    if available == 'yes':
        items = items.filter(available=True)
    elif available == 'no':
        items = items.filter(available=False)
    context = {
        'items': items,
        'query': query,
        'categories': MenuCategory.objects.all(),
        'selected_category': category_id,
        'available_filter': available,
    }
    return render(request, 'restaurant/menu_list.html', context)


def menu_item_create(request):
    form = MenuItemForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        item = form.save()
        messages.success(
            request, f'"{item.name}" added to the menu (৳{item.price}).')
        return redirect('menu_list')
    return render(request, 'restaurant/menu_item_form.html',
                  {'form': form, 'title': 'Add Menu Item'})


def menu_item_update(request, pk):
    item = get_object_or_404(MenuItem, pk=pk)
    form = MenuItemForm(request.POST or None, instance=item)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'"{item.name}" updated.')
        return redirect('menu_list')
    return render(request, 'restaurant/menu_item_form.html',
                  {'form': form, 'title': f'Edit {item.name}'})


def menu_item_delete(request, pk):
    item = get_object_or_404(MenuItem, pk=pk)
    if request.method == 'POST':
        name = item.name
        try:
            item.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}": it is on existing orders.')
            return redirect('menu_list')
        messages.success(request, f'"{name}" removed from the menu.')
        return redirect('menu_list')
    return render(request, 'restaurant/menu_item_confirm_delete.html',
                  {'item': item})


# ---- Menu categories --------------------------------------------

def category_list(request):
    categories = MenuCategory.objects.annotate(
        cat_item_count=Count('items'))
    return render(request, 'restaurant/category_list.html',
                  {'categories': categories})


def category_create(request):
    form = MenuCategoryForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        category = form.save()
        messages.success(
            request, f'Category "{category.name}" added.')
        return redirect('category_list')
    return render(request, 'restaurant/category_form.html',
                  {'form': form, 'title': 'Add Category'})


def category_update(request, pk):
    category = get_object_or_404(MenuCategory, pk=pk)
    form = MenuCategoryForm(request.POST or None, instance=category)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Category "{category.name}" updated.')
        return redirect('category_list')
    return render(request, 'restaurant/category_form.html',
                  {'form': form, 'title': f'Edit {category.name}'})


def category_delete(request, pk):
    category = get_object_or_404(MenuCategory, pk=pk)
    if request.method == 'POST':
        name = category.name
        try:
            category.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}": it still has menu items. '
                'Move or delete those items first.')
            return redirect('category_list')
        messages.success(request, f'Category "{name}" deleted.')
        return redirect('category_list')
    return render(request, 'restaurant/category_confirm_delete.html',
                  {'category': category})


# ---- Tables ------------------------------------------------------

def table_list(request):
    """All tables, optionally filtered by status."""
    status = request.GET.get('status', '')
    tables = Table.objects.all()
    if status in dict(Table.STATUS_CHOICES):
        tables = tables.filter(status=status)
    context = {
        'tables': tables,
        'status_choices': Table.STATUS_CHOICES,
        'status_filter': status,
    }
    return render(request, 'restaurant/table_list.html', context)


def table_create(request):
    form = TableForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        table = form.save()
        messages.success(request, f'{table} added.')
        return redirect('table_list')
    return render(request, 'restaurant/table_form.html',
                  {'form': form, 'title': 'Add Table'})


def table_update(request, pk):
    table = get_object_or_404(Table, pk=pk)
    form = TableForm(request.POST or None, instance=table)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'{table} updated.')
        return redirect('table_list')
    return render(request, 'restaurant/table_form.html',
                  {'form': form, 'title': f'Edit {table}'})


def table_delete(request, pk):
    table = get_object_or_404(Table, pk=pk)
    if request.method == 'POST':
        if table.has_active_order:
            messages.error(
                request,
                f'Cannot delete {table}: it has an active order. '
                'Finish or cancel that order first.')
            return redirect('table_list')
        try:
            table.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete {table}: it has past orders on record.')
            return redirect('table_list')
        messages.success(request, f'{table} deleted.')
        return redirect('table_list')
    return render(request, 'restaurant/table_confirm_delete.html',
                  {'table': table})


# ---- Orders ------------------------------------------------------

def order_list(request):
    """All orders: filter by status or table."""
    status = request.GET.get('status', '')
    table_id = request.GET.get('table', '')
    orders = Order.objects.select_related('table').prefetch_related(
        'order_items__menu_item')
    if status in dict(Order.STATUS_CHOICES):
        orders = orders.filter(status=status)
    if table_id:
        orders = orders.filter(table_id=table_id)
    context = {
        'orders': orders,
        'status_choices': Order.STATUS_CHOICES,
        'status_filter': status,
        'tables': Table.objects.all(),
        'selected_table': table_id,
    }
    return render(request, 'restaurant/order_list.html', context)


def order_detail(request, pk):
    order = get_object_or_404(
        Order.objects.select_related('table')
        .prefetch_related('order_items__menu_item'), pk=pk)
    form = OrderItemForm(request.POST or None)
    if request.method == 'POST':
        if not order.is_active:
            messages.error(
                request,
                'This order is closed; items cannot be added to it.')
            return redirect(order)
        if form.is_valid():
            line = form.save(commit=False)
            line.order = order
            line.save()
            messages.success(
                request,
                f'Added {line.quantity} x {line.menu_item.name} '
                f'to Order #{order.pk}.')
            return redirect(order)
    return render(request, 'restaurant/order_detail.html',
                  {'order': order, 'form': form})


def order_create(request):
    form = OrderForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        order = form.save()
        messages.success(
            request, f'Order #{order.pk} opened for {order.table}.')
        return redirect(order)
    return render(request, 'restaurant/order_form.html',
                  {'form': form, 'title': 'New Order'})


def order_update(request, pk):
    order = get_object_or_404(Order, pk=pk)
    form = OrderForm(request.POST or None, instance=order)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Order #{order.pk} updated.')
        return redirect(order)
    return render(request, 'restaurant/order_form.html',
                  {'form': form, 'title': f'Edit Order #{order.pk}'})


def order_delete(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == 'POST':
        order.delete()
        messages.success(request, f'Order #{pk} deleted.')
        return redirect('order_list')
    return render(request, 'restaurant/order_confirm_delete.html',
                  {'order': order})


def order_item_delete(request, pk):
    line = get_object_or_404(
        OrderItem.objects.select_related('order'), pk=pk)
    order = line.order
    if request.method == 'POST':
        if not order.is_active:
            messages.error(
                request, 'This order is closed; items cannot be removed.')
            return redirect(order)
        line.delete()
        messages.success(
            request, f'Removed {line.menu_item.name} from Order #{order.pk}.')
        return redirect(order)
    return render(request, 'restaurant/order_item_confirm_delete.html',
                  {'line': line, 'order': order})
