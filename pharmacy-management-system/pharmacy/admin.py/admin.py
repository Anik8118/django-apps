"""Admin for the Pharmacy Management System."""
from django.contrib import admin

from .models import (Customer, Medicine, MedicineCategory, Sale,
                     SaleItem, Supplier)


class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0
    fields = ('medicine', 'quantity', 'unit_price')
    readonly_fields = ('unit_price',)


@admin.register(MedicineCategory)
class MedicineCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'medicine_count', 'created_at')
    search_fields = ('name', 'description')
    ordering = ('name',)


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ('name', 'contact_person', 'phone', 'email',
                    'medicine_count')
    search_fields = ('name', 'contact_person', 'phone', 'email')
    ordering = ('name',)


@admin.register(Medicine)
class MedicineAdmin(admin.ModelAdmin):
    list_display = ('name', 'generic_name', 'category', 'supplier',
                    'manufacturer', 'price', 'stock_quantity',
                    'low_stock_threshold', 'expiry_date',
                    'stock_status')
    list_filter = ('category', 'supplier', 'expiry_date')
    search_fields = ('name', 'generic_name', 'manufacturer')
    date_hierarchy = 'expiry_date'
    ordering = ('name',)


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'phone', 'email',
                    'purchase_count', 'total_spent')
    search_fields = ('first_name', 'last_name', 'email', 'phone')
    ordering = ('last_name', 'first_name')


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer', 'sale_date', 'payment_method',
                    'status', 'total_amount', 'total_items')
    list_filter = ('status', 'payment_method', 'sale_date')
    search_fields = ('customer__first_name',
                     'customer__last_name')
    date_hierarchy = 'sale_date'
    ordering = ('-sale_date',)
    inlines = [SaleItemInline]


@admin.register(SaleItem)
class SaleItemAdmin(admin.ModelAdmin):
    list_display = ('id', 'sale', 'medicine', 'quantity',
                    'unit_price', 'line_total')
    list_filter = ('sale__sale_date',)
    search_fields = ('medicine__name', 'medicine__generic_name')
    ordering = ('-pk',)
