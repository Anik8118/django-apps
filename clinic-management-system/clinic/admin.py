"""Admin for the Clinic Management System."""
from django.contrib import admin

from .models import Appointment, Doctor, Patient, Prescription


class AppointmentInline(admin.TabularInline):
    model = Appointment
    extra = 0
    fields = ('patient', 'scheduled_at', 'status', 'reason')
    show_change_link = True


class PrescriptionInline(admin.TabularInline):
    model = Prescription
    extra = 0
    fields = ('diagnosis', 'medication', 'prescribed_date')
    show_change_link = True


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ('name', 'specialization', 'email', 'phone',
                    'fee_display', 'is_active',
                    'appointment_count',
                    'upcoming_appointment_count', 'created_at')
    list_filter = ('specialization', 'is_active')
    search_fields = ('name', 'email', 'phone')
    ordering = ('name',)
    inlines = [AppointmentInline]


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ('name', 'age', 'gender', 'phone', 'email',
                    'blood_group', 'appointment_count',
                    'prescription_count', 'created_at')
    list_filter = ('gender', 'blood_group')
    search_fields = ('name', 'email', 'phone')
    ordering = ('name',)
    inlines = [AppointmentInline, PrescriptionInline]


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('patient', 'doctor', 'scheduled_at', 'status',
                    'reason', 'completed_at')
    list_filter = ('status', 'doctor')
    search_fields = ('patient__name', 'doctor__name', 'reason')
    date_hierarchy = 'scheduled_at'
    ordering = ('scheduled_at',)
    readonly_fields = ('completed_at',)
    inlines = [PrescriptionInline]


@admin.register(Prescription)
class PrescriptionAdmin(admin.ModelAdmin):
    list_display = ('diagnosis', 'patient', 'appointment',
                    'prescribed_date', 'created_at')
    list_filter = ('patient', 'prescribed_date')
    search_fields = ('diagnosis', 'medication',
                     'patient__name')
    date_hierarchy = 'prescribed_date'
    ordering = ('-prescribed_date',)
