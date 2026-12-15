"""Admin for the Inventory Management System."""
from django.contrib import admin

from .models import Category, Product, StockMovement, Supplier


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'product_count', 'created_at')
    search_fields = ('name',)


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ('name', 'contact_person', 'email', 'phone',
                    'product_count')
    search_fields = ('name', 'contact_person', 'email')


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('sku', 'name', 'category', 'supplier', 'unit_price',
                    'quantity_in_stock', 'reorder_level', 'is_low_stock')
    list_filter = ('category', 'supplier')
    search_fields = ('sku', 'name')


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ('product', 'movement_type', 'quantity', 'note',
                    'created_at')
    list_filter = ('movement_type',)
    search_fields = ('product__name', 'product__sku', 'note')
