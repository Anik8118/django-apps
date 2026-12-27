"""Admin for the Customer Relationship Management System."""
from django.contrib import admin

from .models import Contact, Customer, Deal, Interaction


class ContactInline(admin.TabularInline):
    model = Contact
    extra = 0
    fields = ('name', 'role', 'email', 'phone')
    show_change_link = True


class DealInline(admin.TabularInline):
    model = Deal
    extra = 0
    fields = ('title', 'value', 'stage', 'probability',
              'expected_close_date')
    show_change_link = True


class InteractionInline(admin.TabularInline):
    model = Interaction
    extra = 0
    fields = ('interaction_type', 'subject', 'interaction_date',
              'follow_up_date')
    show_change_link = True


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('name', 'company', 'email', 'phone', 'status',
                    'source', 'contact_count', 'open_deal_count',
                    'open_deal_value', 'created_at')
    list_filter = ('status', 'source')
    search_fields = ('name', 'company', 'email', 'phone')
    ordering = ('name',)
    inlines = [ContactInline, DealInline, InteractionInline]


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ('name', 'role', 'customer', 'email', 'phone',
                    'created_at')
    list_filter = ('customer',)
    search_fields = ('name', 'email', 'role',
                     'customer__name')
    ordering = ('name',)


@admin.register(Deal)
class DealAdmin(admin.ModelAdmin):
    list_display = ('title', 'customer', 'value', 'stage',
                    'probability', 'expected_value',
                    'expected_close_date', 'closed_at')
    list_filter = ('stage', 'customer')
    search_fields = ('title', 'customer__name',
                     'customer__company')
    date_hierarchy = 'expected_close_date'
    ordering = ('expected_close_date',)
    readonly_fields = ('closed_at',)
    inlines = [InteractionInline]


@admin.register(Interaction)
class InteractionAdmin(admin.ModelAdmin):
    list_display = ('subject', 'interaction_type', 'customer',
                    'deal', 'interaction_date', 'follow_up_date',
                    'is_overdue')
    list_filter = ('interaction_type', 'customer')
    search_fields = ('subject', 'notes', 'customer__name',
                     'deal__title')
    date_hierarchy = 'interaction_date'
    ordering = ('-interaction_date',)
