"""Views for the E-commerce Product Management System."""
from decimal import Decimal

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render

from .forms import (CategoryForm, CustomerForm, OrderForm,
                    OrderItemFormSet, ProductForm)
from .models import (LOW_STOCK_THRESHOLD, Category, Customer, Order,
                     OrderItem, Product)


def dashboard(request):
    """Home page: sales totals, revenue, low stock, recent orders."""
    orders = Order.objects.exclude(
        status='cancelled').prefetch_related('items')
    revenue = sum((order.total for order in orders), Decimal('0.00'))
    low_stock_products = Product.objects.filter(
        stock_quantity__lte=LOW_STOCK_THRESHOLD,
        is_active=True).order_by('stock_quantity')
    categories = Category.objects.annotate(
        category_product_count=Count('products', distinct=True),
        category_order_count=Count(
            'products__order_items__order', distinct=True),
    )
    context = {
        'total_products': Product.objects.count(),
        'active_products': Product.objects.filter(is_active=True).count(),
        'total_categories': Category.objects.count(),
        'total_customers': Customer.objects.count(),
        'total_orders': Order.objects.count(),
        'pending_orders': Order.objects.filter(status='pending').count(),
        'revenue': revenue,
        'low_stock_products': low_stock_products,
        'low_stock_count': low_stock_products.count(),
        'out_of_stock_count': Product.objects.filter(
            stock_quantity__lte=0).count(),
        'recent_orders': Order.objects.select_related(
            'customer').prefetch_related('items').order_by(
            '-created_at')[:10],
        'categories': categories,
    }
    return render(request, 'store/dashboard.html', context)


# ---- Categories --------------------------------------------------

def category_list(request):
    categories = Category.objects.annotate(
        category_product_count=Count('products', distinct=True))
    return render(request, 'store/category_list.html',
                  {'categories': categories})


def category_create(request):
    form = CategoryForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        category = form.save()
        messages.success(
            request, f'Category "{category.name}" added.')
        return redirect('category_list')
    return render(request, 'store/category_form.html',
                  {'form': form, 'title': 'Add Category'})


def category_update(request, pk):
    category = get_object_or_404(Category, pk=pk)
    form = CategoryForm(request.POST or None, instance=category)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request, f'Category "{category.name}" updated.')
        return redirect('category_list')
    return render(request, 'store/category_form.html',
                  {'form': form,
                   'title': f'Edit {category.name}'})


def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        name = category.name
        try:
            category.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}": it still has products. '
                'Move or delete those products first.')
            return redirect('category_list')
        messages.success(request, f'Category "{name}" deleted.')
        return redirect('category_list')
    return render(request, 'store/category_confirm_delete.html',
                  {'category': category})


# ---- Products ----------------------------------------------------

def product_list(request):
    """All products: search by name or SKU, filter by category,
    stock status or active flag."""
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '')
    stock = request.GET.get('stock', '')
    active = request.GET.get('active', '')
    products = Product.objects.select_related('category')
    if query:
        products = products.filter(
            Q(name__icontains=query) | Q(sku__icontains=query))
    if category_id:
        products = products.filter(category_id=category_id)
    if stock == 'in':
        products = products.filter(
            stock_quantity__gt=LOW_STOCK_THRESHOLD)
    elif stock == 'low':
        products = products.filter(
            stock_quantity__gt=0,
            stock_quantity__lte=LOW_STOCK_THRESHOLD)
    elif stock == 'out':
        products = products.filter(stock_quantity__lte=0)
    if active == 'yes':
        products = products.filter(is_active=True)
    elif active == 'no':
        products = products.filter(is_active=False)
    context = {
        'products': products,
        'query': query,
        'categories': Category.objects.all(),
        'selected_category': category_id,
        'stock_filter': stock,
        'active_filter': active,
    }
    return render(request, 'store/product_list.html', context)


def product_detail(request, pk):
    product = get_object_or_404(
        Product.objects.select_related('category'), pk=pk)
    order_items = product.order_items.select_related(
        'order__customer').order_by('-created_at')[:10]
    return render(request, 'store/product_detail.html',
                  {'product': product, 'order_items': order_items})


def product_create(request):
    form = ProductForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        product = form.save()
        messages.success(request, f'Product "{product.name}" added.')
        return redirect(product)
    return render(request, 'store/product_form.html',
                  {'form': form, 'title': 'Add Product'})


def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, instance=product)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Product "{product.name}" updated.')
        return redirect(product)
    return render(request, 'store/product_form.html',
                  {'form': form,
                   'title': f'Edit {product.name}'})


def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        name = str(product)
        try:
            product.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete {name}: it appears in orders on '
                'record. Deactivate it instead.')
            return redirect('product_list')
        messages.success(request, f'Product {name} deleted.')
        return redirect('product_list')
    return render(request, 'store/product_confirm_delete.html',
                  {'product': product})


# ---- Customers ---------------------------------------------------

def customer_list(request):
    """All customers: search by name, email or phone."""
    query = request.GET.get('q', '').strip()
    customers = Customer.objects.all()
    if query:
        customers = customers.filter(
            Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(email__icontains=query)
            | Q(phone__icontains=query))
    return render(request, 'store/customer_list.html',
                  {'customers': customers, 'query': query})


def customer_detail(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    orders = customer.orders.prefetch_related('items').order_by(
        '-created_at')
    return render(request, 'store/customer_detail.html',
                  {'customer': customer, 'orders': orders})


def customer_create(request):
    form = CustomerForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        customer = form.save()
        messages.success(request, f'Customer {customer} registered.')
        return redirect(customer)
    return render(request, 'store/customer_form.html',
                  {'form': form, 'title': 'Register Customer'})


def customer_update(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    form = CustomerForm(request.POST or None, instance=customer)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Customer {customer} updated.')
        return redirect(customer)
    return render(request, 'store/customer_form.html',
                  {'form': form, 'title': f'Edit {customer}'})


def customer_delete(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == 'POST':
        name = str(customer)
        try:
            customer.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete {name}: they have orders on record.')
            return redirect('customer_list')
        messages.success(request, f'Customer {name} deleted.')
        return redirect('customer_list')
    return render(request, 'store/customer_confirm_delete.html',
                  {'customer': customer})


# ---- Orders ------------------------------------------------------

def order_list(request):
    """All orders: filter by status, customer or date."""
    status = request.GET.get('status', '')
    customer_id = request.GET.get('customer', '')
    date_filter = request.GET.get('date', '')
    orders = Order.objects.select_related('customer').prefetch_related(
        'items')
    if status in dict(Order.STATUS_CHOICES):
        orders = orders.filter(status=status)
    if customer_id:
        orders = orders.filter(customer_id=customer_id)
    if date_filter:
        orders = orders.filter(created_at__date=date_filter)
    context = {
        'orders': orders,
        'status_choices': Order.STATUS_CHOICES,
        'status_filter': status,
        'customers': Customer.objects.all(),
        'selected_customer': customer_id,
        'date_filter': date_filter,
    }
    return render(request, 'store/order_list.html', context)


def order_detail(request, pk):
    order = get_object_or_404(
        Order.objects.select_related('customer').prefetch_related(
            'items__product'), pk=pk)
    return render(request, 'store/order_detail.html',
                  {'order': order})


def order_create(request):
    form = OrderForm(request.POST or None)
    formset = OrderItemFormSet(request.POST or None)
    if request.method == 'POST':
        if form.is_valid() and formset.is_valid():
            order = form.save()
            formset.instance = order
            try:
                formset.save()
            except ValidationError as exc:
                # Stock changed between validation and save: show the
                # error instead of failing, and drop the empty order.
                formset.add_error(None, exc)
                order.delete()
                return render(request, 'store/order_form.html',
                              {'form': form, 'formset': formset,
                               'title': 'Create Order'})
            messages.success(
                request,
                f'Order #{order.pk} created for {order.customer} — '
                f'total ৳{order.total}.')
            return redirect(order)
    return render(request, 'store/order_form.html',
                  {'form': form, 'formset': formset,
                   'title': 'Create Order'})


def order_update(request, pk):
    order = get_object_or_404(Order, pk=pk)
    form = OrderForm(request.POST or None, instance=order)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Order #{order.pk} updated.')
        return redirect(order)
    return render(request, 'store/order_form.html',
                  {'form': form, 'formset': None,
                   'title': f'Edit Order #{order.pk}'})


def order_cancel(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == 'POST':
        try:
            order.cancel()
        except ValidationError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(
                request,
                f'Order #{order.pk} cancelled and its items returned '
                'to stock.')
    return redirect(order)


def order_delete(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == 'POST':
        order.delete()
        messages.success(request, f'Order #{pk} deleted.')
        return redirect('order_list')
    return render(request, 'store/order_confirm_delete.html',
                  {'order': order})
