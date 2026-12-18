"""Admin for the E-commerce Product Management System."""
from django.contrib import admin

from .models import Category, Customer, Order, OrderItem, Product


class ProductInline(admin.TabularInline):
    model = Product
    extra = 0
    fields = ('name', 'sku', 'price', 'stock_quantity', 'is_active')


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    fields = ('product', 'quantity', 'unit_price')
    readonly_fields = ('unit_price',)


class OrderInline(admin.TabularInline):
    model = Order
    extra = 0
    fields = ('status', 'created_at')
    readonly_fields = ('created_at',)
    fk_name = 'customer'


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'product_count', 'created_at')
    search_fields = ('name', 'description')
    inlines = [ProductInline]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'sku', 'category', 'price', 'stock_quantity',
                    'stock_status', 'is_active', 'updated_at')
    list_filter = ('category', 'is_active')
    search_fields = ('name', 'sku', 'description')
    inlines = [OrderItemInline]


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'email', 'phone',
                    'order_count', 'total_spent', 'created_at')
    search_fields = ('first_name', 'last_name', 'email', 'phone')
    date_hierarchy = 'created_at'
    inlines = [OrderInline]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('pk', 'customer', 'status', 'total', 'item_count',
                    'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('customer__first_name', 'customer__last_name',
                     'customer__email', 'notes')
    date_hierarchy = 'created_at'
    inlines = [OrderItemInline]


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('order', 'product', 'quantity', 'unit_price',
                    'subtotal')
    search_fields = ('product__name', 'product__sku',
                     'order__customer__first_name',
                     'order__customer__last_name')
    list_filter = ('order__status',)
