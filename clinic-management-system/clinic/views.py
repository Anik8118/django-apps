"""Views for the Clinic Management System."""
from django.contrib import messages
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (AppointmentForm, DoctorForm, PatientForm,
                    PrescriptionForm)
from .models import Appointment, Doctor, Patient, Prescription


def dashboard(request):
    """Home page: totals, today's appointments and recent
    activity."""
    today = timezone.localdate()
    now = timezone.now()
    doctors = Doctor.objects.all()
    patients = Patient.objects.all()
    appointments = Appointment.objects.select_related(
        'doctor', 'patient')
    prescriptions = Prescription.objects.select_related(
        'patient', 'appointment')
    context = {
        'total_doctors': doctors.count(),
        'active_doctors': doctors.filter(is_active=True).count(),
        'total_patients': patients.count(),
        'total_appointments': appointments.count(),
        'scheduled_appointments': appointments.filter(
            status='scheduled').count(),
        'completed_appointments': appointments.filter(
            status='completed').count(),
        'cancelled_appointments': appointments.filter(
            status='cancelled').count(),
        'no_show_appointments': appointments.filter(
            status='no_show').count(),
        'total_prescriptions': prescriptions.count(),
        'appointments_today': appointments.filter(
            scheduled_at__date=today).count(),
        'upcoming_appointments': appointments.filter(
            status='scheduled', scheduled_at__gte=now).count(),
        'appointments_by_status': [
            (label, appointments.filter(status=value).count())
            for value, label in Appointment.STATUS_CHOICES],
        'doctors_by_specialization': [
            (label, doctors.filter(
                specialization=value).count())
            for value, label in Doctor.SPECIALIZATION_CHOICES
            if doctors.filter(specialization=value).exists()],
        'todays_appointments': appointments.filter(
            scheduled_at__date=today).order_by('scheduled_at')[:8],
        'upcoming_list': appointments.filter(
            status='scheduled', scheduled_at__gte=now).order_by(
            'scheduled_at')[:5],
        'recent_patients': patients.order_by('-created_at')[:5],
        'recent_prescriptions': prescriptions.order_by(
            '-created_at')[:5],
        'today': today,
    }
    return render(request, 'clinic/dashboard.html', context)


def today_appointments(request):
    """All appointments scheduled for today, in time order."""
    today = timezone.localdate()
    appointments = Appointment.objects.select_related(
        'doctor', 'patient').filter(scheduled_at__date=today)
    context = {
        'today': today,
        'scheduled': appointments.filter(
            status='scheduled').order_by('scheduled_at'),
        'completed': appointments.filter(
            status='completed').order_by('scheduled_at'),
        'cancelled': appointments.filter(
            status='cancelled').order_by('scheduled_at'),
        'no_show': appointments.filter(
            status='no_show').order_by('scheduled_at'),
    }
    return render(request, 'clinic/today_list.html', context)


# ---- Doctors -----------------------------------------------------

def doctor_list(request):
    query = request.GET.get('q', '').strip()
    specialization = request.GET.get('specialization', '')
    doctors = Doctor.objects.all()
    if query:
        doctors = doctors.filter(
            Q(name__icontains=query)
            | Q(email__icontains=query)
            | Q(phone__icontains=query))
    if specialization in dict(Doctor.SPECIALIZATION_CHOICES):
        doctors = doctors.filter(specialization=specialization)
    context = {
        'doctors': doctors,
        'query': query,
        'specialization_choices': Doctor.SPECIALIZATION_CHOICES,
        'specialization_filter': specialization,
    }
    return render(request, 'clinic/doctor_list.html', context)


def doctor_detail(request, pk):
    doctor = get_object_or_404(Doctor, pk=pk)
    context = {
        'doctor': doctor,
        'appointments': doctor.appointments.select_related(
            'patient').order_by('scheduled_at'),
        'upcoming': doctor.appointments.select_related(
            'patient').filter(
            status='scheduled',
            scheduled_at__gte=timezone.now()).order_by(
            'scheduled_at'),
    }
    return render(request, 'clinic/doctor_detail.html', context)


def doctor_create(request):
    form = DoctorForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        doctor = form.save()
        messages.success(request, f'Doctor "{doctor.name}" added.')
        return redirect(doctor)
    return render(request, 'clinic/doctor_form.html',
                  {'form': form, 'title': 'Add Doctor'})


def doctor_update(request, pk):
    doctor = get_object_or_404(Doctor, pk=pk)
    form = DoctorForm(request.POST or None, instance=doctor)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request, f'Doctor "{doctor.name}" updated.')
        return redirect(doctor)
    return render(request, 'clinic/doctor_form.html',
                  {'form': form,
                   'title': f'Edit Doctor "{doctor.name}"'})


def doctor_delete(request, pk):
    doctor = get_object_or_404(Doctor, pk=pk)
    if request.method == 'POST':
        name = str(doctor)
        try:
            doctor.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}": they still have '
                f'appointments.')
            return redirect('doctor_list')
        messages.success(request, f'Doctor "{name}" deleted.')
        return redirect('doctor_list')
    return render(request, 'clinic/doctor_confirm_delete.html',
                  {'doctor': doctor})


# ---- Patients ----------------------------------------------------

def patient_list(request):
    query = request.GET.get('q', '').strip()
    gender = request.GET.get('gender', '')
    blood_group = request.GET.get('blood_group', '')
    patients = Patient.objects.all()
    if query:
        patients = patients.filter(
            Q(name__icontains=query)
            | Q(email__icontains=query)
            | Q(phone__icontains=query))
    if gender in dict(Patient.GENDER_CHOICES):
        patients = patients.filter(gender=gender)
    if blood_group in dict(Patient.BLOOD_GROUP_CHOICES):
        patients = patients.filter(blood_group=blood_group)
    context = {
        'patients': patients,
        'query': query,
        'gender_choices': Patient.GENDER_CHOICES,
        'gender_filter': gender,
        'blood_group_choices': Patient.BLOOD_GROUP_CHOICES,
        'blood_group_filter': blood_group,
    }
    return render(request, 'clinic/patient_list.html', context)


def patient_detail(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    context = {
        'patient': patient,
        'appointments': patient.appointments.select_related(
            'doctor').order_by('scheduled_at'),
        'prescriptions': patient.prescriptions.select_related(
            'appointment').order_by('-prescribed_date'),
    }
    return render(request, 'clinic/patient_detail.html', context)


def patient_create(request):
    form = PatientForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        patient = form.save()
        messages.success(
            request, f'Patient "{patient.name}" registered.')
        return redirect(patient)
    return render(request, 'clinic/patient_form.html',
                  {'form': form, 'title': 'Register Patient'})


def patient_update(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    form = PatientForm(request.POST or None, instance=patient)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request, f'Patient "{patient.name}" updated.')
        return redirect(patient)
    return render(request, 'clinic/patient_form.html',
                  {'form': form,
                   'title': f'Edit Patient "{patient.name}"'})


def patient_delete(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    if request.method == 'POST':
        name = str(patient)
        patient.delete()
        messages.success(request, f'Patient "{name}" deleted.')
        return redirect('patient_list')
    return render(request, 'clinic/patient_confirm_delete.html',
                  {'patient': patient})


# ---- Appointments ------------------------------------------------

def appointment_list(request):
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    doctor_id = request.GET.get('doctor', '')
    patient_id = request.GET.get('patient', '')
    appointments = Appointment.objects.select_related(
        'doctor', 'patient')
    if query:
        appointments = appointments.filter(
            Q(doctor__name__icontains=query)
            | Q(patient__name__icontains=query)
            | Q(reason__icontains=query))
    if status in dict(Appointment.STATUS_CHOICES):
        appointments = appointments.filter(status=status)
    if doctor_id:
        appointments = appointments.filter(doctor_id=doctor_id)
    if patient_id:
        appointments = appointments.filter(patient_id=patient_id)
    context = {
        'appointments': appointments,
        'query': query,
        'status_choices': Appointment.STATUS_CHOICES,
        'status_filter': status,
        'doctors': Doctor.objects.all(),
        'selected_doctor': doctor_id,
        'patients': Patient.objects.all(),
        'selected_patient': patient_id,
    }
    return render(request, 'clinic/appointment_list.html',
                  context)


def appointment_detail(request, pk):
    appointment = get_object_or_404(
        Appointment.objects.select_related('doctor', 'patient'),
        pk=pk)
    prescriptions = appointment.prescriptions.select_related(
        'patient').order_by('-prescribed_date')
    return render(request, 'clinic/appointment_detail.html',
                  {'appointment': appointment,
                   'prescriptions': prescriptions})


def appointment_create(request, doctor_pk=None, patient_pk=None):
    doctor = None
    patient = None
    if doctor_pk is not None:
        doctor = get_object_or_404(Doctor, pk=doctor_pk)
    if patient_pk is not None:
        patient = get_object_or_404(Patient, pk=patient_pk)
    form = AppointmentForm(request.POST or None, doctor=doctor,
                           patient=patient)
    if request.method == 'POST' and form.is_valid():
        try:
            appointment = form.save()
        except Exception as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(
                request,
                f'Appointment booked for '
                f'"{appointment.patient.name}".')
            return redirect(appointment)
    if doctor and patient:
        title = (f'Book Appointment: {patient.name} with '
                 f'{doctor.name}')
    elif doctor:
        title = f'Book Appointment with {doctor.name}'
    elif patient:
        title = f'Book Appointment for {patient.name}'
    else:
        title = 'Book Appointment'
    return render(request, 'clinic/appointment_form.html',
                  {'form': form, 'title': title,
                   'doctor': doctor, 'patient': patient})


def appointment_update(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk)
    form = AppointmentForm(request.POST or None,
                           instance=appointment)
    if request.method == 'POST' and form.is_valid():
        try:
            form.save()
        except Exception as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(
                request, 'Appointment updated.')
            return redirect(appointment)
    return render(request, 'clinic/appointment_form.html',
                  {'form': form,
                   'title': f'Edit Appointment — '
                            f'{appointment.patient.name}',
                   'doctor': appointment.doctor,
                   'patient': appointment.patient})


def appointment_delete(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk)
    if request.method == 'POST':
        if appointment.is_completed:
            messages.error(
                request,
                'Cannot delete this appointment: it is '
                'completed and part of the clinic record.')
            return redirect(appointment)
        name = str(appointment)
        doctor = appointment.doctor
        appointment.delete()
        messages.success(
            request, f'Appointment "{name}" deleted.')
        return redirect(doctor)
    return render(request,
                  'clinic/appointment_confirm_delete.html',
                  {'appointment': appointment})


def appointment_mark(request, pk, result):
    """Mark a scheduled appointment completed / cancelled /
    no-show, in one click."""
    appointment = get_object_or_404(Appointment, pk=pk)
    if result not in ('completed', 'cancelled', 'no_show'):
        messages.error(request, 'Unknown appointment result.')
        return redirect(appointment)
    if request.method == 'POST':
        if appointment.is_completed:
            messages.error(
                request,
                'This appointment is already completed.')
            return redirect(appointment)
        appointment.status = result
        try:
            appointment.save()
        except Exception as exc:
            messages.error(request, str(exc))
            return redirect(appointment)
        messages.success(
            request,
            f'Appointment marked as '
            f'{appointment.get_status_display().lower()}.')
        return redirect(appointment)
    return render(request, 'clinic/appointment_confirm_mark.html',
                  {'appointment': appointment, 'result': result})


# ---- Prescriptions -----------------------------------------------

def prescription_list(request):
    query = request.GET.get('q', '').strip()
    patient_id = request.GET.get('patient', '')
    prescriptions = Prescription.objects.select_related(
        'patient', 'appointment__doctor')
    if query:
        prescriptions = prescriptions.filter(
            Q(diagnosis__icontains=query)
            | Q(medication__icontains=query)
            | Q(patient__name__icontains=query))
    if patient_id:
        prescriptions = prescriptions.filter(patient_id=patient_id)
    context = {
        'prescriptions': prescriptions,
        'query': query,
        'patients': Patient.objects.all(),
        'selected_patient': patient_id,
    }
    return render(request, 'clinic/prescription_list.html',
                  context)


def prescription_detail(request, pk):
    prescription = get_object_or_404(
        Prescription.objects.select_related(
            'patient', 'appointment__doctor'), pk=pk)
    return render(request, 'clinic/prescription_detail.html',
                  {'prescription': prescription})


def prescription_create(request, appointment_pk=None,
                        patient_pk=None):
    appointment = None
    patient = None
    if appointment_pk is not None:
        appointment = get_object_or_404(
            Appointment, pk=appointment_pk)
    if patient_pk is not None:
        patient = get_object_or_404(Patient, pk=patient_pk)
    form = PrescriptionForm(request.POST or None,
                            appointment=appointment,
                            patient=patient)
    if request.method == 'POST' and form.is_valid():
        try:
            prescription = form.save()
        except Exception as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(
                request,
                f'Prescription for '
                f'"{prescription.patient.name}" saved.')
            return redirect(prescription)
    if appointment:
        title = (f'Write Prescription — '
                 f'{appointment.patient.name}')
    elif patient:
        title = f'Write Prescription for {patient.name}'
    else:
        title = 'Write Prescription'
    return render(request, 'clinic/prescription_form.html',
                  {'form': form, 'title': title,
                   'appointment': appointment,
                   'patient': patient})


def prescription_update(request, pk):
    prescription = get_object_or_404(Prescription, pk=pk)
    form = PrescriptionForm(request.POST or None,
                            instance=prescription)
    if request.method == 'POST' and form.is_valid():
        try:
            form.save()
        except Exception as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(
                request, 'Prescription updated.')
            return redirect(prescription)
    return render(request, 'clinic/prescription_form.html',
                  {'form': form,
                   'title': f'Edit Prescription — '
                            f'{prescription.patient.name}',
                   'appointment': prescription.appointment,
                   'patient': prescription.patient})


def prescription_delete(request, pk):
    prescription = get_object_or_404(Prescription, pk=pk)
    if request.method == 'POST':
        name = str(prescription)
        patient = prescription.patient
        prescription.delete()
        messages.success(
            request, f'Prescription "{name}" deleted.')
        return redirect(patient)
    return render(request,
                  'clinic/prescription_confirm_delete.html',
                  {'prescription': prescription})
