"""Admin for the Gym Management System."""
from django.contrib import admin

from .models import (ClassBooking, GymClass, Member, Membership,
                     MembershipPlan, Payment, Trainer)


class MembershipInline(admin.TabularInline):
    model = Membership
    extra = 0
    fields = ('plan', 'start_date', 'end_date', 'status')
    readonly_fields = ('end_date',)


class ClassBookingInline(admin.TabularInline):
    model = ClassBooking
    extra = 0
    fields = ('member', 'gym_class', 'status', 'booked_date')
    readonly_fields = ('booked_date',)


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    fields = ('amount', 'payment_date', 'method', 'status')


@admin.register(MembershipPlan)
class MembershipPlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'duration_months', 'fee',
                    'member_count', 'active_member_count')
    search_fields = ('name', 'description')
    ordering = ('fee', 'name')


@admin.register(Trainer)
class TrainerAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'phone', 'email',
                    'specialization', 'hire_date', 'class_count')
    list_filter = ('specialization',)
    search_fields = ('first_name', 'last_name', 'email',
                     'specialization')
    ordering = ('last_name', 'first_name')
    inlines = []


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'phone', 'email',
                    'gender', 'joined_date', 'membership_status',
                    'total_paid')
    list_filter = ('gender', 'joined_date')
    search_fields = ('first_name', 'last_name', 'email', 'phone')
    date_hierarchy = 'joined_date'
    ordering = ('last_name', 'first_name')
    inlines = [MembershipInline]


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ('id', 'member', 'plan', 'start_date', 'end_date',
                    'status', 'fee', 'amount_paid', 'balance_due')
    list_filter = ('status', 'plan', 'start_date')
    search_fields = ('member__first_name', 'member__last_name',
                     'plan__name')
    date_hierarchy = 'start_date'
    ordering = ('-start_date',)
    inlines = [PaymentInline]


@admin.register(GymClass)
class GymClassAdmin(admin.ModelAdmin):
    list_display = ('name', 'trainer', 'day_of_week', 'start_time',
                    'end_time', 'capacity', 'booked_count',
                    'spots_left')
    list_filter = ('day_of_week', 'trainer')
    search_fields = ('name', 'trainer__first_name',
                     'trainer__last_name')
    ordering = ('day_of_week', 'start_time')
    inlines = [ClassBookingInline]


@admin.register(ClassBooking)
class ClassBookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'member', 'gym_class', 'booked_date',
                    'status')
    list_filter = ('status', 'gym_class', 'booked_date')
    search_fields = ('member__first_name', 'member__last_name',
                     'gym_class__name')
    date_hierarchy = 'booked_date'
    ordering = ('-booked_date',)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('id', 'membership', 'amount', 'payment_date',
                    'method', 'status')
    list_filter = ('status', 'method', 'payment_date')
    search_fields = ('membership__member__first_name',
                     'membership__member__last_name')
    date_hierarchy = 'payment_date'
    ordering = ('-payment_date',)
