"""Forms for the Clinic Management System."""
from django import forms

from .models import Appointment, Doctor, Patient, Prescription


class DoctorForm(forms.ModelForm):
    class Meta:
        model = Doctor
        fields = ['name', 'specialization', 'email', 'phone',
                  'consultation_fee', 'is_active']


class PatientForm(forms.ModelForm):
    class Meta:
        model = Patient
        fields = ['name', 'age', 'gender', 'phone', 'email',
                  'blood_group', 'address']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
        }


class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ['doctor', 'patient', 'scheduled_at', 'status',
                  'reason', 'notes']
        widgets = {
            'scheduled_at': forms.DateTimeInput(
                attrs={'type': 'datetime-local'}),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, doctor=None, patient=None,
                 **kwargs):
        super().__init__(*args, **kwargs)
        if doctor is not None:
            self.fields['doctor'].initial = doctor
            self.fields['doctor'].queryset = Doctor.objects.filter(
                pk=doctor.pk)
        if patient is not None:
            self.fields['patient'].initial = patient
            self.fields['patient'].queryset = Patient.objects.filter(
                pk=patient.pk)


class PrescriptionForm(forms.ModelForm):
    class Meta:
        model = Prescription
        fields = ['appointment', 'patient', 'diagnosis',
                  'medication', 'dosage', 'treatment',
                  'prescribed_date']
        widgets = {
            'medication': forms.Textarea(attrs={'rows': 4}),
            'treatment': forms.Textarea(attrs={'rows': 3}),
            'prescribed_date': forms.DateInput(
                attrs={'type': 'date'}),
        }

    def __init__(self, *args, appointment=None, patient=None,
                 **kwargs):
        super().__init__(*args, **kwargs)
        if appointment is not None:
            self.fields['appointment'].initial = appointment
            self.fields['appointment'].queryset = (
                Appointment.objects.filter(pk=appointment.pk))
            self.fields['patient'].initial = appointment.patient
            self.fields['patient'].queryset = Patient.objects.filter(
                pk=appointment.patient_id)
        elif patient is not None:
            self.fields['patient'].initial = patient
            self.fields['patient'].queryset = Patient.objects.filter(
                pk=patient.pk)
            self.fields['appointment'].queryset = (
                Appointment.objects.filter(patient=patient))
