"""Admin for the Real Estate Management System."""
from django.contrib import admin

from .models import (Agent, Client, Deal, Inquiry, Property,
                     SiteVisit)


class InquiryInline(admin.TabularInline):
    model = Inquiry
    extra = 0
    fields = ('name', 'email', 'phone', 'status')
    show_change_link = True


class SiteVisitInline(admin.TabularInline):
    model = SiteVisit
    extra = 0
    fields = ('client', 'agent', 'scheduled_at', 'status')
    show_change_link = True


class DealInline(admin.TabularInline):
    model = Deal
    extra = 0
    fields = ('client', 'agent', 'agreed_price', 'status',
              'deal_date')
    show_change_link = True


class PropertyInline(admin.TabularInline):
    model = Property
    extra = 0
    fields = ('title', 'property_type', 'purpose', 'price',
              'location', 'status')
    show_change_link = True


@admin.register(Agent)
class AgentAdmin(admin.ModelAdmin):
    list_display = ('name', 'agency', 'email', 'phone',
                    'commission_rate', 'is_active',
                    'property_count', 'available_property_count',
                    'deal_count', 'created_at')
    list_filter = ('is_active', 'agency')
    search_fields = ('name', 'email', 'phone', 'agency')
    ordering = ('name',)
    inlines = [PropertyInline]


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ('name', 'client_type', 'email', 'phone',
                    'budget_display', 'preferred_area',
                    'visit_count', 'deal_count', 'created_at')
    list_filter = ('client_type',)
    search_fields = ('name', 'email', 'phone', 'preferred_area')
    ordering = ('name',)
    inlines = [InquiryInline, SiteVisitInline, DealInline]


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = ('title', 'property_type', 'purpose',
                    'price_display', 'area_sqft', 'bedrooms',
                    'location', 'status', 'agent', 'listed_date')
    list_filter = ('property_type', 'purpose', 'status', 'agent')
    search_fields = ('title', 'location', 'agent__name')
    date_hierarchy = 'listed_date'
    ordering = ('-listed_date',)
    inlines = [InquiryInline, SiteVisitInline, DealInline]


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = ('name', 'property', 'email', 'phone',
                    'status', 'created_at')
    list_filter = ('status', 'property')
    search_fields = ('name', 'email', 'phone',
                     'property__title')
    ordering = ('-created_at',)


@admin.register(SiteVisit)
class SiteVisitAdmin(admin.ModelAdmin):
    list_display = ('property', 'client', 'agent',
                    'scheduled_at', 'status', 'completed_at')
    list_filter = ('status', 'agent')
    search_fields = ('property__title', 'client__name',
                     'agent__name')
    date_hierarchy = 'scheduled_at'
    ordering = ('scheduled_at',)
    readonly_fields = ('completed_at',)


@admin.register(Deal)
class DealAdmin(admin.ModelAdmin):
    list_display = ('property', 'client', 'agent',
                    'price_display', 'commission', 'deal_date',
                    'status')
    list_filter = ('status', 'agent')
    search_fields = ('property__title', 'client__name',
                     'agent__name')
    date_hierarchy = 'deal_date'
    ordering = ('-deal_date',)
