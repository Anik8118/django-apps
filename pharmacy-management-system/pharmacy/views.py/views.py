"""Views for the Pharmacy Management System."""
from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import F, Q, Sum
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (CustomerForm, MedicineCategoryForm, MedicineForm,
                    SaleForm, SaleItemForm, SupplierForm)
from .models import (EXPIRY_WARNING_DAYS, Customer, Medicine,
                     MedicineCategory, Sale, SaleItem, Supplier)


def dashboard(request):
    """Home page: stock, expiry and sales stats, warnings, and
    recent activity."""
    today = timezone.localdate()
    month_start = today.replace(day=1)
    completed = Sale.objects.filter(status='completed')
    todays_sales = completed.filter(sale_date=today)
    context = {
        'total_medicines': Medicine.objects.count(),
        'total_categories': MedicineCategory.objects.count(),
        'total_suppliers': Supplier.objects.count(),
        'total_customers': Customer.objects.count(),
        'low_stock_medicines': Medicine.objects.filter(
            stock_quantity__gt=0,
            stock_quantity__lte=F('low_stock_threshold')),
        'low_stock_count': Medicine.objects.filter(
            stock_quantity__gt=0,
            stock_quantity__lte=F('low_stock_threshold')
        ).count(),
        'out_of_stock_count': Medicine.objects.filter(
            stock_quantity=0).count(),
        'expired_medicines': Medicine.objects.filter(
            expiry_date__lt=today),
        'expired_count': Medicine.objects.filter(
            expiry_date__lt=today).count(),
        'expiring_soon': Medicine.objects.filter(
            expiry_date__gte=today,
            expiry_date__lte=today + timedelta(
                days=EXPIRY_WARNING_DAYS)).order_by('expiry_date'),
        'expiring_soon_count': Medicine.objects.filter(
            expiry_date__gte=today,
            expiry_date__lte=today + timedelta(
                days=EXPIRY_WARNING_DAYS)).count(),
        'todays_sales_count': todays_sales.count(),
        'todays_revenue': sum(
            (sale.total_amount for sale in todays_sales),
            Decimal('0.00')),
        'monthly_revenue': sum(
            (sale.total_amount
             for sale in completed.filter(sale_date__gte=month_start)),
            Decimal('0.00')),
        'total_revenue': sum(
            (sale.total_amount for sale in completed),
            Decimal('0.00')),
        'total_sales': Sale.objects.count(),
        'recent_sales': Sale.objects.select_related(
            'customer').order_by('-created_at')[:10],
        'recent_medicines': Medicine.objects.select_related(
            'category').order_by('-created_at')[:5],
    }
    return render(request, 'pharmacy/dashboard.html', context)


# ---- Medicine categories -----------------------------------------

def category_list(request):
    query = request.GET.get('q', '').strip()
    categories = MedicineCategory.objects.all()
    if query:
        categories = categories.filter(name__icontains=query)
    return render(request, 'pharmacy/category_list.html',
                  {'categories': categories, 'query': query})


def category_create(request):
    form = MedicineCategoryForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        category = form.save()
        messages.success(
            request, f'Category "{category.name}" added.')
        return redirect('category_list')
    return render(request, 'pharmacy/category_form.html',
                  {'form': form, 'title': 'Add Medicine Category'})


def category_update(request, pk):
    category = get_object_or_404(MedicineCategory, pk=pk)
    form = MedicineCategoryForm(request.POST or None,
                                instance=category)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request, f'Category "{category.name}" updated.')
        return redirect('category_list')
    return render(request, 'pharmacy/category_form.html',
                  {'form': form,
                   'title': f'Edit Category "{category.name}"'})


def category_delete(request, pk):
    category = get_object_or_404(MedicineCategory, pk=pk)
    if request.method == 'POST':
        name = category.name
        try:
            category.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}": it still has medicines.')
            return redirect('category_list')
        messages.success(request, f'Category "{name}" deleted.')
        return redirect('category_list')
    return render(request, 'pharmacy/category_confirm_delete.html',
                  {'category': category})


# ---- Suppliers ---------------------------------------------------

def supplier_list(request):
    query = request.GET.get('q', '').strip()
    suppliers = Supplier.objects.all()
    if query:
        suppliers = suppliers.filter(
            Q(name__icontains=query)
            | Q(contact_person__icontains=query)
            | Q(phone__icontains=query)
            | Q(email__icontains=query))
    return render(request, 'pharmacy/supplier_list.html',
                  {'suppliers': suppliers, 'query': query})


def supplier_detail(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    medicines = supplier.medicines.select_related('category')
    return render(request, 'pharmacy/supplier_detail.html',
                  {'supplier': supplier, 'medicines': medicines})


def supplier_create(request):
    form = SupplierForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        supplier = form.save()
        messages.success(request, f'Supplier "{supplier}" added.')
        return redirect(supplier)
    return render(request, 'pharmacy/supplier_form.html',
                  {'form': form, 'title': 'Add Supplier'})


def supplier_update(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    form = SupplierForm(request.POST or None, instance=supplier)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Supplier "{supplier}" updated.')
        return redirect(supplier)
    return render(request, 'pharmacy/supplier_form.html',
                  {'form': form,
                   'title': f'Edit Supplier "{supplier}"'})


def supplier_delete(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    if request.method == 'POST':
        name = str(supplier)
        try:
            supplier.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}": it still supplies '
                'medicines.')
            return redirect('supplier_list')
        messages.success(request, f'Supplier "{name}" deleted.')
        return redirect('supplier_list')
    return render(request, 'pharmacy/supplier_confirm_delete.html',
                  {'supplier': supplier})


# ---- Medicines ---------------------------------------------------

def medicine_list(request):
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '')
    stock = request.GET.get('stock', '')
    today = timezone.localdate()
    medicines = Medicine.objects.select_related(
        'category', 'supplier')
    if query:
        medicines = medicines.filter(
            Q(name__icontains=query)
            | Q(generic_name__icontains=query)
            | Q(manufacturer__icontains=query))
    if category_id:
        medicines = medicines.filter(category_id=category_id)
    if stock == 'in_stock':
        medicines = medicines.filter(
            stock_quantity__gt=F('low_stock_threshold'),
            expiry_date__gte=today)
    elif stock == 'low_stock':
        medicines = medicines.filter(
            stock_quantity__gt=0,
            stock_quantity__lte=F('low_stock_threshold'))
    elif stock == 'out_of_stock':
        medicines = medicines.filter(stock_quantity=0)
    elif stock == 'expired':
        medicines = medicines.filter(expiry_date__lt=today)
    elif stock == 'expiring_soon':
        medicines = medicines.filter(
            expiry_date__gte=today,
            expiry_date__lte=today + timedelta(
                days=EXPIRY_WARNING_DAYS))
    context = {
        'medicines': medicines,
        'query': query,
        'categories': MedicineCategory.objects.all(),
        'selected_category': category_id,
        'stock_filter': stock,
    }
    return render(request, 'pharmacy/medicine_list.html', context)


def medicine_detail(request, pk):
    medicine = get_object_or_404(
        Medicine.objects.select_related('category', 'supplier'),
        pk=pk)
    sales = SaleItem.objects.filter(
        medicine=medicine).select_related(
        'sale', 'sale__customer').order_by('-created_at')[:20]
    return render(request, 'pharmacy/medicine_detail.html',
                  {'medicine': medicine, 'sales': sales})


def medicine_create(request):
    form = MedicineForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        medicine = form.save()
        messages.success(
            request, f'Medicine "{medicine.name}" added.')
        return redirect(medicine)
    return render(request, 'pharmacy/medicine_form.html',
                  {'form': form, 'title': 'Add Medicine'})


def medicine_update(request, pk):
    medicine = get_object_or_404(Medicine, pk=pk)
    form = MedicineForm(request.POST or None, instance=medicine)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request, f'Medicine "{medicine.name}" updated.')
        return redirect(medicine)
    return render(request, 'pharmacy/medicine_form.html',
                  {'form': form,
                   'title': f'Edit Medicine "{medicine.name}"'})


def medicine_delete(request, pk):
    medicine = get_object_or_404(Medicine, pk=pk)
    if request.method == 'POST':
        name = medicine.name
        try:
            medicine.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}": it appears on sales.')
            return redirect('medicine_list')
        messages.success(request, f'Medicine "{name}" deleted.')
        return redirect('medicine_list')
    return render(request, 'pharmacy/medicine_confirm_delete.html',
                  {'medicine': medicine})


# ---- Customers ---------------------------------------------------

def customer_list(request):
    query = request.GET.get('q', '').strip()
    customers = Customer.objects.all()
    if query:
        customers = customers.filter(
            Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(email__icontains=query)
            | Q(phone__icontains=query))
    return render(request, 'pharmacy/customer_list.html',
                  {'customers': customers, 'query': query})


def customer_detail(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    sales = customer.sales.select_related(
        'customer').order_by('-sale_date')
    return render(request, 'pharmacy/customer_detail.html',
                  {'customer': customer, 'sales': sales})


def customer_create(request):
    form = CustomerForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        customer = form.save()
        messages.success(request, f'Customer {customer} added.')
        return redirect(customer)
    return render(request, 'pharmacy/customer_form.html',
                  {'form': form, 'title': 'Add Customer'})


def customer_update(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    form = CustomerForm(request.POST or None, instance=customer)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Customer {customer} updated.')
        return redirect(customer)
    return render(request, 'pharmacy/customer_form.html',
                  {'form': form,
                   'title': f'Edit Customer {customer}'})


def customer_delete(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == 'POST':
        name = str(customer)
        try:
            customer.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete {name}: they have sales on record.')
            return redirect('customer_list')
        messages.success(request, f'Customer {name} deleted.')
        return redirect('customer_list')
    return render(request, 'pharmacy/customer_confirm_delete.html',
                  {'customer': customer})


# ---- Sales -------------------------------------------------------

def sale_list(request):
    status = request.GET.get('status', '')
    method = request.GET.get('method', '')
    query = request.GET.get('q', '').strip()
    sales = Sale.objects.select_related('customer')
    if status in dict(Sale.STATUS_CHOICES):
        sales = sales.filter(status=status)
    if method in dict(Sale.METHOD_CHOICES):
        sales = sales.filter(payment_method=method)
    if query:
        sales = sales.filter(
            Q(customer__first_name__icontains=query)
            | Q(customer__last_name__icontains=query))
    context = {
        'sales': sales,
        'query': query,
        'status_choices': Sale.STATUS_CHOICES,
        'status_filter': status,
        'method_choices': Sale.METHOD_CHOICES,
        'method_filter': method,
    }
    return render(request, 'pharmacy/sale_list.html', context)


def sale_detail(request, pk):
    sale = get_object_or_404(
        Sale.objects.select_related('customer'), pk=pk)
    items = sale.items.select_related('medicine')
    item_form = SaleItemForm()
    return render(request, 'pharmacy/sale_detail.html',
                  {'sale': sale, 'items': items,
                   'item_form': item_form})


def sale_create(request):
    form = SaleForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        sale = form.save()
        messages.success(
            request,
            f'Sale #{sale.pk} created. Add medicines to it below.')
        return redirect(sale)
    return render(request, 'pharmacy/sale_form.html',
                  {'form': form, 'title': 'New Sale'})


def sale_update(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    form = SaleForm(request.POST or None, instance=sale)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Sale #{sale.pk} updated.')
        return redirect(sale)
    return render(request, 'pharmacy/sale_form.html',
                  {'form': form,
                   'title': f'Edit Sale #{sale.pk}'})


def sale_delete(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    if request.method == 'POST':
        if sale.status == 'completed':
            # Return the sold units to stock before deleting.
            for item in sale.items.all():
                item.medicine.stock_quantity += item.quantity
                item.medicine.save(
                    update_fields=['stock_quantity'])
        sale.delete()
        messages.success(request, f'Sale #{pk} deleted.')
        return redirect('sale_list')
    return render(request, 'pharmacy/sale_confirm_delete.html',
                  {'sale': sale})


def sale_cancel(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    if request.method == 'POST':
        try:
            sale.cancel()
        except ValidationError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(
                request,
                f'Sale #{sale.pk} cancelled and stock restored.')
    return redirect(sale)


def sale_item_create(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    if sale.status != 'completed':
        messages.error(
            request,
            'Items cannot be added to a cancelled sale.')
        return redirect(sale)
    form = SaleItemForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        item = form.save(commit=False)
        item.sale = sale
        try:
            item.save()
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            messages.success(
                request,
                f'Added {item.quantity} x {item.medicine.name} '
                f'to Sale #{sale.pk}.')
            return redirect(sale)
    return render(request, 'pharmacy/sale_item_form.html',
                  {'form': form, 'sale': sale,
                   'title': f'Add Medicine to Sale #{sale.pk}'})


def sale_item_delete(request, sale_pk, pk):
    item = get_object_or_404(SaleItem, pk=pk, sale_id=sale_pk)
    sale = item.sale
    if request.method == 'POST':
        item.delete()
        messages.success(
            request,
            f'Removed {item.medicine.name} from Sale #{sale.pk}.')
        return redirect(sale)
    return render(request, 'pharmacy/sale_item_confirm_delete.html',
                  {'item': item, 'sale': sale})
