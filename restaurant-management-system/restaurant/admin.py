"""Admin for the Restaurant Management System."""
from django.contrib import admin

from .models import MenuCategory, MenuItem, Order, OrderItem, Table


@admin.register(MenuCategory)
class MenuCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'item_count', 'created_at')
    search_fields = ('name', 'description')


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'available',
                    'updated_at')
    list_filter = ('category', 'available')
    search_fields = ('name', 'description')


@admin.register(Table)
class TableAdmin(admin.ModelAdmin):
    list_display = ('number', 'seats', 'status', 'has_active_order')
    list_filter = ('status',)
    search_fields = ('number',)

    def has_active_order(self, obj):
        return obj.has_active_order
    has_active_order.boolean = True
    has_active_order.short_description = 'Active order'


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 1


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'table', 'status', 'item_count', 'total',
                    'created_at')
    list_filter = ('status', 'table', 'created_at')
    search_fields = ('table__number', 'notes')
    inlines = [OrderItemInline]
    date_hierarchy = 'created_at'


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('order', 'menu_item', 'quantity', 'unit_price',
                    'line_total', 'created_at')
    list_filter = ('menu_item__category',)
    search_fields = ('menu_item__name', 'order__table__number')
