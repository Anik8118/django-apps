"""Tests for the Hospital Management System."""
from datetime import date, time, timedelta

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Appointment, Department, Doctor, Patient

TODAY = timezone.localdate()
TOMORROW = TODAY + timedelta(days=1)
YESTERDAY = TODAY - timedelta(days=1)


def make_department(name='Cardiology'):
    return Department.objects.create(name=name)


def make_doctor(department=None, available=True):
    return Doctor.objects.create(
        first_name='Ayesha', last_name='Rahman',
        department=department or make_department(),
        specialization='Cardiologist', phone='01700000000',
        email='ayesha@example.com', available=available)


def make_patient(first_name='Karim'):
    return Patient.objects.create(
        first_name=first_name, last_name='Uddin',
        date_of_birth=date(1990, 5, 15), gender='male',
        phone='01800000000', blood_group='O+')


def make_appointment(doctor=None, patient=None, appt_date=None,
                     appt_time=time(10, 0), status='scheduled'):
    return Appointment.objects.create(
        patient=patient or make_patient(),
        doctor=doctor or make_doctor(),
        date=appt_date or TOMORROW, time=appt_time,
        status=status, reason='Fever')


class DepartmentModelTests(TestCase):
    def test_str_returns_name(self):
        dept = make_department()
        self.assertEqual(str(dept), 'Cardiology')

    def test_name_must_be_unique(self):
        make_department()
        with self.assertRaises(IntegrityError):
            Department.objects.create(name='Cardiology')

    def test_doctor_count_property(self):
        dept = make_department()
        make_doctor(department=dept)
        make_doctor(department=dept)
        self.assertEqual(dept.doctor_count, 2)


class DoctorModelTests(TestCase):
    def test_str_includes_name_and_specialization(self):
        doctor = make_doctor()
        self.assertEqual(str(doctor),
                         'Dr. Ayesha Rahman (Cardiologist)')

    def test_full_name(self):
        self.assertEqual(make_doctor().full_name, 'Dr. Ayesha Rahman')

    def test_upcoming_appointment_count(self):
        doctor = make_doctor()
        make_appointment(doctor=doctor)
        make_appointment(doctor=doctor, appt_time=time(11, 0))
        self.assertEqual(doctor.upcoming_appointment_count, 2)


class PatientModelTests(TestCase):
    def test_age_is_calculated(self):
        patient = make_patient()
        expected = TODAY.year - 1990 - (
            (TODAY.month, TODAY.day) < (5, 15))
        self.assertEqual(patient.age, expected)

    def test_future_date_of_birth_is_rejected(self):
        patient = Patient(
            first_name='Future', last_name='Baby',
            date_of_birth=TODAY + timedelta(days=1), gender='male',
            phone='01900000000')
        with self.assertRaises(ValidationError):
            patient.full_clean()

    def test_str_returns_full_name(self):
        self.assertEqual(str(make_patient()), 'Karim Uddin')


class AppointmentModelTests(TestCase):
    def test_past_date_is_rejected(self):
        appt = Appointment(
            patient=make_patient(), doctor=make_doctor(),
            date=YESTERDAY, time=time(10, 0), reason='Check-up')
        with self.assertRaises(ValidationError):
            appt.full_clean()

    def test_double_booking_same_doctor_same_slot_is_rejected(self):
        doctor = make_doctor()
        make_appointment(doctor=doctor)
        clash = Appointment(
            patient=make_patient(first_name='Rina'), doctor=doctor,
            date=TOMORROW, time=time(10, 0), reason='Cough')
        with self.assertRaises(ValidationError):
            clash.full_clean()

    def test_same_slot_with_different_doctor_is_allowed(self):
        doctor1 = make_doctor()
        doctor2 = Doctor.objects.create(
            first_name='Tanvir', last_name='Hossain',
            department=doctor1.department, specialization='Surgeon')
        make_appointment(doctor=doctor1)
        appt = make_appointment(doctor=doctor2)
        self.assertEqual(appt.status, 'scheduled')

    def test_cancelled_appointment_frees_the_slot(self):
        doctor = make_doctor()
        make_appointment(doctor=doctor, status='cancelled')
        appt = make_appointment(doctor=doctor)
        self.assertEqual(appt.status, 'scheduled')

    def test_unavailable_doctor_cannot_take_new_appointments(self):
        doctor = make_doctor(available=False)
        appt = Appointment(
            patient=make_patient(), doctor=doctor,
            date=TOMORROW, time=time(10, 0), reason='Check-up')
        with self.assertRaises(ValidationError):
            appt.full_clean()

    def test_is_active_only_when_scheduled(self):
        appt = make_appointment()
        self.assertTrue(appt.is_active)
        appt.status = 'completed'
        appt.save()
        self.assertFalse(appt.is_active)


class PageTests(TestCase):
    def setUp(self):
        self.dept = make_department()
        self.doctor = make_doctor(department=self.dept)
        self.patient = make_patient()
        self.appt = make_appointment(
            doctor=self.doctor, patient=self.patient)

    def test_dashboard_returns_200_and_shows_counts(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Total Patients')
        self.assertContains(response, 'Cardiology')

    def test_doctor_list_returns_200(self):
        response = self.client.get(reverse('doctor_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Ayesha Rahman')

    def test_doctor_detail_returns_200(self):
        response = self.client.get(
            reverse('doctor_detail', args=[self.doctor.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Cardiologist')

    def test_patient_list_returns_200(self):
        response = self.client.get(reverse('patient_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Karim Uddin')

    def test_patient_detail_returns_200(self):
        response = self.client.get(
            reverse('patient_detail', args=[self.patient.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'O+')

    def test_appointment_list_returns_200(self):
        response = self.client.get(reverse('appointment_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Fever')

    def test_appointment_detail_returns_200(self):
        response = self.client.get(
            reverse('appointment_detail', args=[self.appt.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Fever')

    def test_department_list_returns_200(self):
        response = self.client.get(reverse('department_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Cardiology')

    def test_doctor_search_filters_results(self):
        response = self.client.get(reverse('doctor_list'), {'q': 'Ayesha'})
        self.assertContains(response, 'Ayesha Rahman')
        response = self.client.get(reverse('doctor_list'), {'q': 'Nobody'})
        self.assertNotContains(response, 'Ayesha Rahman')


class CrudFlowTests(TestCase):
    def setUp(self):
        self.dept = make_department()
        self.doctor = make_doctor(department=self.dept)
        self.patient = make_patient()

    def test_book_appointment_via_form(self):
        response = self.client.post(reverse('appointment_create'), {
            'patient': self.patient.pk, 'doctor': self.doctor.pk,
            'date': TOMORROW, 'time': '14:30', 'status': 'scheduled',
            'reason': 'Headache', 'notes': ''})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Appointment.objects.count(), 1)
        self.assertEqual(Appointment.objects.first().reason, 'Headache')

    def test_double_booking_via_form_is_rejected(self):
        make_appointment(doctor=self.doctor, patient=self.patient)
        response = self.client.post(reverse('appointment_create'), {
            'patient': self.patient.pk, 'doctor': self.doctor.pk,
            'date': TOMORROW, 'time': '10:00', 'status': 'scheduled',
            'reason': 'Second visit', 'notes': ''})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Appointment.objects.count(), 1)

    def test_register_patient_via_form(self):
        response = self.client.post(reverse('patient_create'), {
            'first_name': 'Salma', 'last_name': 'Begum',
            'date_of_birth': '1985-03-20', 'gender': 'female',
            'phone': '01600000000', 'email': '', 'address': '',
            'blood_group': 'A+'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Patient.objects.filter(
            first_name='Salma').exists())

    def test_delete_appointment_via_post(self):
        appt = make_appointment(doctor=self.doctor, patient=self.patient)
        response = self.client.post(
            reverse('appointment_delete', args=[appt.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Appointment.objects.count(), 0)

    def test_department_with_doctors_cannot_be_deleted(self):
        response = self.client.post(
            reverse('department_delete', args=[self.dept.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Department.objects.filter(pk=self.dept.pk).exists())


class AdminTests(TestCase):
    def test_admin_pages_load(self):
        User.objects.create_superuser(
            'admin', 'admin@example.com', 'password123')
        self.client.login(username='admin', password='password123')
        for url_name in ('admin:hospital_department_changelist',
                         'admin:hospital_doctor_changelist',
                         'admin:hospital_patient_changelist',
                         'admin:hospital_appointment_changelist'):
            response = self.client.get(reverse(url_name))
            self.assertEqual(response.status_code, 200, url_name)
