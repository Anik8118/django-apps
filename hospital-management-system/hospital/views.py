"""Views for the Hospital Management System."""
from django.contrib import messages
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (AppointmentForm, DepartmentForm, DoctorForm,
                    PatientForm)
from .models import Appointment, Department, Doctor, Patient


def dashboard(request):
    """Home page: today's appointments, totals, and department counts."""
    today = timezone.localdate()
    todays_appointments = Appointment.objects.filter(
        date=today).select_related('patient', 'doctor__department')
    departments = Department.objects.annotate(
        dept_doctor_count=Count('doctors', distinct=True),
        dept_appointment_count=Count(
            'doctors__appointments',
            filter=Q(doctors__appointments__date=today),
            distinct=True),
    )
    context = {
        'today': today,
        'total_patients': Patient.objects.count(),
        'total_doctors': Doctor.objects.count(),
        'total_departments': Department.objects.count(),
        'total_appointments': Appointment.objects.count(),
        'todays_appointment_count': todays_appointments.filter(
            status='scheduled').count(),
        'todays_appointments': todays_appointments.order_by('time'),
        'upcoming_appointments': Appointment.objects.filter(
            status='scheduled', date__gte=today).select_related(
            'patient', 'doctor__department').order_by('date', 'time')[:10],
        'departments': departments,
        'available_doctors': Doctor.objects.filter(
            available=True).count(),
    }
    return render(request, 'hospital/dashboard.html', context)


# ---- Departments -------------------------------------------------

def department_list(request):
    departments = Department.objects.annotate(
        dept_doctor_count=Count('doctors', distinct=True),
        dept_patient_count=Count('doctors__appointments__patient',
                                 distinct=True))
    return render(request, 'hospital/department_list.html',
                  {'departments': departments})


def department_create(request):
    form = DepartmentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        department = form.save()
        messages.success(
            request, f'Department "{department.name}" added.')
        return redirect('department_list')
    return render(request, 'hospital/department_form.html',
                  {'form': form, 'title': 'Add Department'})


def department_update(request, pk):
    department = get_object_or_404(Department, pk=pk)
    form = DepartmentForm(request.POST or None, instance=department)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request, f'Department "{department.name}" updated.')
        return redirect('department_list')
    return render(request, 'hospital/department_form.html',
                  {'form': form,
                   'title': f'Edit {department.name}'})


def department_delete(request, pk):
    department = get_object_or_404(Department, pk=pk)
    if request.method == 'POST':
        name = department.name
        try:
            department.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}": it still has doctors. '
                'Move or delete those doctors first.')
            return redirect('department_list')
        messages.success(request, f'Department "{name}" deleted.')
        return redirect('department_list')
    return render(request, 'hospital/department_confirm_delete.html',
                  {'department': department})


# ---- Doctors -----------------------------------------------------

def doctor_list(request):
    """All doctors: search by name or specialization, filter by
    department or availability."""
    query = request.GET.get('q', '').strip()
    department_id = request.GET.get('department', '')
    available = request.GET.get('available', '')
    doctors = Doctor.objects.select_related('department')
    if query:
        doctors = doctors.filter(
            Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(specialization__icontains=query))
    if department_id:
        doctors = doctors.filter(department_id=department_id)
    if available == 'yes':
        doctors = doctors.filter(available=True)
    elif available == 'no':
        doctors = doctors.filter(available=False)
    context = {
        'doctors': doctors,
        'query': query,
        'departments': Department.objects.all(),
        'selected_department': department_id,
        'available_filter': available,
    }
    return render(request, 'hospital/doctor_list.html', context)


def doctor_detail(request, pk):
    doctor = get_object_or_404(
        Doctor.objects.select_related('department'), pk=pk)
    appointments = doctor.appointments.select_related(
        'patient').order_by('-date', '-time')
    return render(request, 'hospital/doctor_detail.html',
                  {'doctor': doctor, 'appointments': appointments})


def doctor_create(request):
    form = DoctorForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        doctor = form.save()
        messages.success(request, f'{doctor.full_name} added.')
        return redirect(doctor)
    return render(request, 'hospital/doctor_form.html',
                  {'form': form, 'title': 'Add Doctor'})


def doctor_update(request, pk):
    doctor = get_object_or_404(Doctor, pk=pk)
    form = DoctorForm(request.POST or None, instance=doctor)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'{doctor.full_name} updated.')
        return redirect(doctor)
    return render(request, 'hospital/doctor_form.html',
                  {'form': form, 'title': f'Edit {doctor.full_name}'})


def doctor_delete(request, pk):
    doctor = get_object_or_404(Doctor, pk=pk)
    if request.method == 'POST':
        name = doctor.full_name
        try:
            doctor.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete {name}: they have appointments on '
                'record. Cancel or reassign those first.')
            return redirect('doctor_list')
        messages.success(request, f'{name} removed.')
        return redirect('doctor_list')
    return render(request, 'hospital/doctor_confirm_delete.html',
                  {'doctor': doctor})


# ---- Patients ----------------------------------------------------

def patient_list(request):
    """All patients: search by name or phone."""
    query = request.GET.get('q', '').strip()
    patients = Patient.objects.all()
    if query:
        patients = patients.filter(
            Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(phone__icontains=query))
    return render(request, 'hospital/patient_list.html',
                  {'patients': patients, 'query': query})


def patient_detail(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    appointments = patient.appointments.select_related(
        'doctor__department').order_by('-date', '-time')
    return render(request, 'hospital/patient_detail.html',
                  {'patient': patient, 'appointments': appointments})


def patient_create(request):
    form = PatientForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        patient = form.save()
        messages.success(request, f'Patient {patient} registered.')
        return redirect(patient)
    return render(request, 'hospital/patient_form.html',
                  {'form': form, 'title': 'Register Patient'})


def patient_update(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    form = PatientForm(request.POST or None, instance=patient)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Patient {patient} updated.')
        return redirect(patient)
    return render(request, 'hospital/patient_form.html',
                  {'form': form, 'title': f'Edit {patient}'})


def patient_delete(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    if request.method == 'POST':
        name = str(patient)
        patient.delete()
        messages.success(request, f'Patient {name} deleted.')
        return redirect('patient_list')
    return render(request, 'hospital/patient_confirm_delete.html',
                  {'patient': patient})


# ---- Appointments ------------------------------------------------

def appointment_list(request):
    """All appointments: filter by status, doctor or date."""
    status = request.GET.get('status', '')
    doctor_id = request.GET.get('doctor', '')
    date_filter = request.GET.get('date', '')
    appointments = Appointment.objects.select_related(
        'patient', 'doctor__department')
    if status in dict(Appointment.STATUS_CHOICES):
        appointments = appointments.filter(status=status)
    if doctor_id:
        appointments = appointments.filter(doctor_id=doctor_id)
    if date_filter:
        appointments = appointments.filter(date=date_filter)
    context = {
        'appointments': appointments,
        'status_choices': Appointment.STATUS_CHOICES,
        'status_filter': status,
        'doctors': Doctor.objects.all(),
        'selected_doctor': doctor_id,
        'date_filter': date_filter,
    }
    return render(request, 'hospital/appointment_list.html', context)


def appointment_detail(request, pk):
    appointment = get_object_or_404(
        Appointment.objects.select_related(
            'patient', 'doctor__department'), pk=pk)
    return render(request, 'hospital/appointment_detail.html',
                  {'appointment': appointment})


def appointment_create(request):
    form = AppointmentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        appointment = form.save()
        messages.success(
            request,
            f'Appointment booked: {appointment.patient} with '
            f'{appointment.doctor.full_name} on {appointment.date} '
            f'at {appointment.time}.')
        return redirect(appointment)
    return render(request, 'hospital/appointment_form.html',
                  {'form': form, 'title': 'Book Appointment'})


def appointment_update(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk)
    form = AppointmentForm(request.POST or None, instance=appointment)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Appointment updated.')
        return redirect(appointment)
    return render(request, 'hospital/appointment_form.html',
                  {'form': form,
                   'title': f'Edit Appointment #{appointment.pk}'})


def appointment_delete(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk)
    if request.method == 'POST':
        appointment.delete()
        messages.success(request, f'Appointment #{pk} deleted.')
        return redirect('appointment_list')
    return render(request, 'hospital/appointment_confirm_delete.html',
                  {'appointment': appointment})
