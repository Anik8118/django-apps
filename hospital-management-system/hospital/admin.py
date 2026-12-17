"""Admin for the Hospital Management System."""
from django.contrib import admin

from .models import Appointment, Department, Doctor, Patient


class DoctorInline(admin.TabularInline):
    model = Doctor
    extra = 0
    fields = ('first_name', 'last_name', 'specialization', 'available')


class DoctorAppointmentInline(admin.TabularInline):
    model = Appointment
    extra = 0
    fields = ('patient', 'date', 'time', 'status', 'reason')
    fk_name = 'doctor'


class PatientAppointmentInline(admin.TabularInline):
    model = Appointment
    extra = 0
    fields = ('doctor', 'date', 'time', 'status', 'reason')
    fk_name = 'patient'


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'doctor_count', 'created_at')
    search_fields = ('name', 'description')
    inlines = [DoctorInline]


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'department', 'specialization',
                    'available', 'upcoming_appointment_count')
    list_filter = ('department', 'available')
    search_fields = ('first_name', 'last_name', 'specialization')
    inlines = [DoctorAppointmentInline]


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'age', 'gender',
                    'blood_group', 'phone', 'created_at')
    list_filter = ('gender', 'blood_group')
    search_fields = ('first_name', 'last_name', 'phone', 'email')
    date_hierarchy = 'created_at'
    inlines = [PatientAppointmentInline]


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('patient', 'doctor', 'date', 'time', 'status',
                    'reason')
    list_filter = ('status', 'date', 'doctor__department')
    search_fields = ('patient__first_name', 'patient__last_name',
                     'doctor__first_name', 'doctor__last_name', 'reason')
    date_hierarchy = 'date'
