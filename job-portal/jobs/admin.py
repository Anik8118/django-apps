"""Admin for the Job Portal."""
from django.contrib import admin

from .models import Application, Category, Company, Job


class JobInline(admin.TabularInline):
    model = Job
    extra = 0
    fields = ('title', 'category', 'location', 'job_type',
              'application_deadline', 'is_active')
    show_change_link = True


class ApplicationInline(admin.TabularInline):
    model = Application
    extra = 0
    fields = ('applicant_name', 'applicant_email',
              'applicant_phone', 'status')
    readonly_fields = ('applicant_email',)
    show_change_link = True


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'job_count', 'created_at')
    search_fields = ('name',)
    ordering = ('name',)
    inlines = [JobInline]


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'location', 'website',
                    'job_count', 'active_job_count')
    list_filter = ('location',)
    search_fields = ('name', 'location')
    ordering = ('name',)
    inlines = [JobInline]


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ('title', 'company', 'category', 'location',
                    'job_type', 'salary_min', 'salary_max',
                    'application_deadline', 'is_active',
                    'is_open', 'application_count', 'posted_date')
    list_filter = ('job_type', 'category', 'company', 'is_active')
    search_fields = ('title', 'description', 'company__name',
                     'location')
    date_hierarchy = 'posted_date'
    ordering = ('-posted_date',)
    inlines = [ApplicationInline]


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('applicant_name', 'applicant_email',
                    'applicant_phone', 'job', 'status',
                    'applied_at')
    list_filter = ('status', 'job__category', 'job__company')
    search_fields = ('applicant_name', 'applicant_email',
                     'applicant_phone', 'job__title')
    date_hierarchy = 'applied_at'
    ordering = ('-applied_at',)
