"""Admin for the Employee Management System."""
from django.contrib import admin

from .models import Department, Employee


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'location', 'employee_count',
                    'active_employee_count', 'created_at')
    search_fields = ('name', 'location')


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('employee_id', 'name', 'email', 'department',
                    'designation', 'status', 'joining_date', 'salary')
    list_filter = ('department', 'status', 'joining_date')
    search_fields = ('name', 'employee_id', 'email', 'designation')
    date_hierarchy = 'joining_date'
