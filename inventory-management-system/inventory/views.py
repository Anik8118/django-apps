"""Views for the Inventory Management System."""
from django.contrib import messages
from django.db.models import F, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, \
    ListView, UpdateView

from .forms import CategoryForm, ProductForm, StockMovementForm, SupplierForm
from .models import Category, Product, StockMovement, Supplier


def dashboard(request):
    """Overview: totals, stock value, low-stock alerts, recent activity."""
    products = Product.objects.all()
    low_stock = [p for p in products if p.is_low_stock]
    total_value = products.aggregate(
        total=Sum(F('unit_price') * F('quantity_in_stock')))['total'] or 0
    context = {
        'total_products': products.count(),
        'total_categories': Category.objects.count(),
        'total_suppliers': Supplier.objects.count(),
        'total_stock_units': products.aggregate(
            total=Sum('quantity_in_stock'))['total'] or 0,
        'total_stock_value': total_value,
        'low_stock_products': low_stock,
        'low_stock_count': len(low_stock),
        'recent_movements': StockMovement.objects.select_related(
            'product')[:10],
        'recent_products': products.order_by('-created_at')[:5],
    }
    return render(request, 'inventory/dashboard.html', context)


class ProductListView(ListView):
    model = Product
    template_name = 'inventory/product_list.html'
    context_object_name = 'products'
    paginate_by = 20

    def get_queryset(self):
        qs = super().get_queryset().select_related('category', 'supplier')
        q = self.request.GET.get('q')
        if q:
            qs = qs.filter(name__icontains=q) | qs.filter(sku__icontains=q)
        category = self.request.GET.get('category')
        if category:
            qs = qs.filter(category_id=category)
        if self.request.GET.get('low_stock') == '1':
            qs = [p for p in qs if p.is_low_stock]
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        return context


class ProductDetailView(DetailView):
    model = Product
    template_name = 'inventory/product_detail.html'
    context_object_name = 'product'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['movements'] = self.object.movements.all()[:20]
        return context


class ProductCreateView(CreateView):
    model = Product
    form_class = ProductForm
    template_name = 'inventory/product_form.html'

    def form_valid(self, form):
        messages.success(self.request, 'Product added successfully.')
        return super().form_valid(form)


class ProductUpdateView(UpdateView):
    model = Product
    form_class = ProductForm
    template_name = 'inventory/product_form.html'

    def form_valid(self, form):
        messages.success(self.request, 'Product updated successfully.')
        return super().form_valid(form)


class ProductDeleteView(DeleteView):
    model = Product
    template_name = 'inventory/product_confirm_delete.html'
    success_url = reverse_lazy('product_list')

    def form_valid(self, form):
        messages.success(self.request, 'Product deleted successfully.')
        return super().form_valid(form)


class CategoryListView(ListView):
    model = Category
    template_name = 'inventory/category_list.html'
    context_object_name = 'categories'


class CategoryCreateView(CreateView):
    model = Category
    form_class = CategoryForm
    template_name = 'inventory/category_form.html'
    success_url = reverse_lazy('category_list')

    def form_valid(self, form):
        messages.success(self.request, 'Category added successfully.')
        return super().form_valid(form)


class CategoryUpdateView(UpdateView):
    model = Category
    form_class = CategoryForm
    template_name = 'inventory/category_form.html'
    success_url = reverse_lazy('category_list')


class CategoryDeleteView(DeleteView):
    model = Category
    template_name = 'inventory/category_confirm_delete.html'
    success_url = reverse_lazy('category_list')


class SupplierListView(ListView):
    model = Supplier
    template_name = 'inventory/supplier_list.html'
    context_object_name = 'suppliers'


class SupplierCreateView(CreateView):
    model = Supplier
    form_class = SupplierForm
    template_name = 'inventory/supplier_form.html'
    success_url = reverse_lazy('supplier_list')

    def form_valid(self, form):
        messages.success(self.request, 'Supplier added successfully.')
        return super().form_valid(form)


class SupplierUpdateView(UpdateView):
    model = Supplier
    form_class = SupplierForm
    template_name = 'inventory/supplier_form.html'
    success_url = reverse_lazy('supplier_list')


class SupplierDeleteView(DeleteView):
    model = Supplier
    template_name = 'inventory/supplier_confirm_delete.html'
    success_url = reverse_lazy('supplier_list')


class StockMovementListView(ListView):
    model = StockMovement
    template_name = 'inventory/movement_list.html'
    context_object_name = 'movements'
    paginate_by = 20


def stock_movement_create(request, pk=None):
    """Record a stock in / out / adjustment, optionally for one product."""
    product = get_object_or_404(Product, pk=pk) if pk else None
    if request.method == 'POST':
        form = StockMovementForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Stock movement recorded.')
            return redirect('movement_list')
    else:
        form = StockMovementForm(initial={'product': product} if product else None)
    return render(request, 'inventory/movement_form.html',
                  {'form': form, 'product': product})
