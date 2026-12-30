"""Admin for the Food Delivery Management System."""
from django.contrib import admin

from .models import (Category, Customer, DeliveryPartner,
                     MenuItem, Order, OrderItem, Restaurant)


class CategoryInline(admin.TabularInline):
    model = Category
    extra = 0
    fields = ('name', 'description')
    show_change_link = True


class MenuItemInline(admin.TabularInline):
    model = MenuItem
    extra = 0
    fields = ('name', 'category', 'price', 'is_available',
              'is_veg')
    show_change_link = True


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    fields = ('menu_item', 'quantity', 'unit_price')
    show_change_link = True


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = ('name', 'cuisine', 'phone', 'rating',
                    'is_open', 'delivery_fee',
                    'min_order_amount', 'menu_item_count',
                    'order_count')
    list_filter = ('cuisine', 'is_open')
    search_fields = ('name', 'phone', 'email', 'address')
    ordering = ('name',)
    inlines = [CategoryInline, MenuItemInline]


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'restaurant', 'description')
    list_filter = ('restaurant',)
    search_fields = ('name', 'restaurant__name')
    ordering = ('restaurant__name', 'name')


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'restaurant', 'category',
                    'price_display', 'is_available', 'is_veg',
                    'preparation_time_minutes')
    list_filter = ('restaurant', 'category', 'is_available',
                   'is_veg')
    search_fields = ('name', 'restaurant__name')
    ordering = ('restaurant__name', 'name')


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'email', 'area',
                    'order_count', 'created_at')
    search_fields = ('name', 'phone', 'email', 'area')
    ordering = ('name',)


@admin.register(DeliveryPartner)
class DeliveryPartnerAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'vehicle_type',
                    'vehicle_number', 'is_available',
                    'is_active', 'total_deliveries')
    list_filter = ('vehicle_type', 'is_available', 'is_active')
    search_fields = ('name', 'phone', 'vehicle_number')
    ordering = ('name',)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer', 'restaurant',
                    'delivery_partner', 'status', 'delivery_fee',
                    'order_date')
    list_filter = ('status', 'restaurant', 'delivery_partner')
    search_fields = ('customer__name', 'restaurant__name',
                     'delivery_address')
    date_hierarchy = 'order_date'
    ordering = ('-order_date',)
    inlines = [OrderItemInline]


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('order', 'menu_item', 'quantity',
                    'unit_price', 'line_total')
    list_filter = ('menu_item__restaurant',)
    search_fields = ('menu_item__name', 'order__customer__name')
