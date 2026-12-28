"""Tests for the Clinic Management System."""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Appointment, Doctor, Patient, Prescription


def make_doctor(name='Dr. Rahim Uddin',
                email='rahim@clinic.com',
                specialization='general', fee=Decimal('800.00')):
    return Doctor.objects.create(
        name=name, specialization=specialization, email=email,
        phone='01711111111', consultation_fee=fee)


def make_patient(name='Karim Hasan', age=32, phone='01722222222'):
    return Patient.objects.create(
        name=name, age=age, gender='male', phone=phone,
        email='karim@example.com', blood_group='O+',
        address='Dhaka, Bangladesh')


def make_appointment(doctor=None, patient=None,
                     hours_ahead=24, status='scheduled',
                     reason='Fever and cough'):
    return Appointment.objects.create(
        doctor=doctor or make_doctor(),
        patient=patient or make_patient(),
        scheduled_at=timezone.now()
        + timedelta(hours=hours_ahead),
        status=status, reason=reason)


def make_prescription(appointment=None, patient=None,
                      diagnosis='Viral fever',
                      days_ago=0):
    appointment = appointment or make_appointment()
    return Prescription.objects.create(
        appointment=appointment,
        patient=patient or appointment.patient,
        diagnosis=diagnosis,
        medication='Paracetamol 500mg',
        dosage='1 tablet twice daily after meals',
        treatment='Rest and plenty of fluids.',
        prescribed_date=timezone.localdate()
        - timedelta(days=days_ago))


class DoctorTests(TestCase):
    def test_doctor_str(self):
        self.assertEqual(str(make_doctor()),
                         'Dr. Rahim Uddin — General Physician')

    def test_fee_display(self):
        self.assertEqual(make_doctor().fee_display, '\u09f3800')

    def test_duplicate_email_blocked(self):
        make_doctor()
        with self.assertRaises(ValidationError):
            Doctor.objects.create(
                name='Dr. Copy', specialization='general',
                email='rahim@clinic.com', phone='01733333333',
                consultation_fee=Decimal('500.00'))

    def test_duplicate_email_blocked_at_db_level(self):
        make_doctor()
        with self.assertRaises(IntegrityError):
            Doctor.objects.bulk_create([
                Doctor(name='Dr. Copy', specialization='general',
                       email='rahim@clinic.com',
                       phone='01733333333',
                       consultation_fee=Decimal('500.00'))])

    def test_negative_fee_blocked(self):
        with self.assertRaises(ValidationError):
            Doctor.objects.create(
                name='Dr. Cheap', specialization='general',
                email='cheap@clinic.com', phone='01744444444',
                consultation_fee=Decimal('-100.00'))

    def test_doctor_counts(self):
        doctor = make_doctor()
        patient = make_patient()
        make_appointment(doctor=doctor, patient=patient)
        make_appointment(doctor=doctor, patient=patient,
                         hours_ahead=48, reason='Follow-up')
        self.assertEqual(doctor.appointment_count, 2)
        self.assertEqual(doctor.upcoming_appointment_count, 2)


class PatientTests(TestCase):
    def test_patient_str(self):
        self.assertEqual(str(make_patient()), 'Karim Hasan (32)')

    def test_age_over_120_blocked(self):
        with self.assertRaises(ValidationError):
            Patient.objects.create(
                name='Too Old', age=150, gender='male',
                phone='01755555555')

    def test_patient_counts(self):
        patient = make_patient()
        appointment = make_appointment(patient=patient)
        make_prescription(appointment=appointment)
        self.assertEqual(patient.appointment_count, 1)
        self.assertEqual(patient.prescription_count, 1)
        self.assertEqual(patient.upcoming_appointment_count, 1)


class AppointmentTests(TestCase):
    def test_appointment_str(self):
        appointment = make_appointment()
        self.assertIn('Karim Hasan with Dr. Rahim Uddin',
                      str(appointment))

    def test_past_appointment_blocked(self):
        with self.assertRaises(ValidationError):
            make_appointment(hours_ahead=-2)

    def test_double_booking_blocked(self):
        doctor = make_doctor()
        patient = make_patient()
        slot = timezone.now() + timedelta(hours=24)
        Appointment.objects.create(
            doctor=doctor, patient=patient, scheduled_at=slot)
        with self.assertRaises(ValidationError):
            Appointment.objects.create(
                doctor=doctor,
                patient=make_patient(name='Sara Ahmed',
                                     phone='01766666666'),
                scheduled_at=slot)

    def test_double_booking_blocked_at_db_level(self):
        doctor = make_doctor()
        patient = make_patient()
        slot = timezone.now() + timedelta(hours=24)
        Appointment.objects.create(
            doctor=doctor, patient=patient, scheduled_at=slot)
        with self.assertRaises(IntegrityError):
            Appointment.objects.bulk_create([
                Appointment(doctor=doctor, patient=patient,
                            scheduled_at=slot)])

    def test_same_slot_different_doctor_allowed(self):
        slot = timezone.now() + timedelta(hours=24)
        patient = make_patient()
        Appointment.objects.create(
            doctor=make_doctor(), patient=patient,
            scheduled_at=slot)
        other = Appointment.objects.create(
            doctor=make_doctor(name='Dr. Sara Ahmed',
                               email='sara@clinic.com'),
            patient=patient, scheduled_at=slot)
        self.assertEqual(other.doctor.name, 'Dr. Sara Ahmed')

    def test_cancelled_slot_can_be_rebooked(self):
        doctor = make_doctor()
        patient = make_patient()
        slot = timezone.now() + timedelta(hours=24)
        old = Appointment.objects.create(
            doctor=doctor, patient=patient, scheduled_at=slot)
        old.status = 'cancelled'
        old.save()
        new = Appointment.objects.create(
            doctor=doctor, patient=patient, scheduled_at=slot)
        self.assertEqual(new.status, 'scheduled')

    def test_inactive_doctor_cannot_take_appointments(self):
        doctor = make_doctor()
        doctor.is_active = False
        doctor.save()
        with self.assertRaises(ValidationError):
            make_appointment(doctor=doctor)

    def test_completing_sets_completed_at(self):
        appointment = make_appointment()
        self.assertIsNone(appointment.completed_at)
        appointment.status = 'completed'
        appointment.save()
        self.assertIsNotNone(appointment.completed_at)

    def test_completed_appointment_cannot_be_edited(self):
        appointment = make_appointment(status='completed')
        appointment.reason = 'Changed reason'
        with self.assertRaises(ValidationError):
            appointment.save()

    def test_is_open_and_is_completed(self):
        doctor = make_doctor()
        patient = make_patient()
        appointment = make_appointment(doctor=doctor,
                                       patient=patient)
        self.assertTrue(appointment.is_open)
        self.assertFalse(appointment.is_completed)
        completed = make_appointment(doctor=doctor,
                                     patient=patient,
                                     hours_ahead=48,
                                     status='completed')
        self.assertTrue(completed.is_completed)
        self.assertFalse(completed.is_open)


class PrescriptionTests(TestCase):
    def test_prescription_str(self):
        prescription = make_prescription()
        self.assertIn('Viral fever — Karim Hasan',
                      str(prescription))

    def test_future_prescribed_date_blocked(self):
        appointment = make_appointment()
        with self.assertRaises(ValidationError):
            Prescription.objects.create(
                appointment=appointment,
                patient=appointment.patient,
                diagnosis='Flu', medication='Rest',
                prescribed_date=timezone.localdate()
                + timedelta(days=1))

    def test_patient_must_match_appointment_patient(self):
        appointment = make_appointment()
        other = make_patient(name='Sara Ahmed',
                             phone='01777777777')
        with self.assertRaises(ValidationError):
            Prescription.objects.create(
                appointment=appointment, patient=other,
                diagnosis='Flu', medication='Rest')

    def test_cancelled_appointment_no_prescription(self):
        appointment = make_appointment()
        appointment.status = 'cancelled'
        appointment.save()
        with self.assertRaises(ValidationError):
            Prescription.objects.create(
                appointment=appointment,
                patient=appointment.patient,
                diagnosis='Flu', medication='Rest')

    def test_prescription_for_completed_appointment_allowed(self):
        appointment = make_appointment(status='completed')
        prescription = Prescription.objects.create(
            appointment=appointment, patient=appointment.patient,
            diagnosis='Flu', medication='Rest')
        self.assertEqual(prescription.diagnosis, 'Flu')


class ViewTests(TestCase):
    def setUp(self):
        self.doctor = make_doctor()
        self.patient = make_patient()
        self.appointment = make_appointment(
            doctor=self.doctor, patient=self.patient)
        self.prescription = make_prescription(
            appointment=self.appointment)
        self.admin = User.objects.create_superuser(
            'admin', 'admin@example.com', 'password123')

    def test_dashboard_returns_200(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Total Doctors')
        self.assertContains(response, 'Total Patients')
        self.assertContains(response, 'Dr. Rahim Uddin')
        self.assertContains(response, 'Karim Hasan')

    def test_today_list_returns_200(self):
        response = self.client.get(reverse('today_appointments'))
        self.assertEqual(response.status_code, 200)

    def test_doctor_list_returns_200(self):
        response = self.client.get(reverse('doctor_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Dr. Rahim Uddin')

    def test_doctor_list_search(self):
        response = self.client.get(
            reverse('doctor_list'), {'q': 'Rahim'})
        self.assertContains(response, 'Dr. Rahim Uddin')
        response = self.client.get(
            reverse('doctor_list'), {'q': 'NoSuchDoctor'})
        self.assertNotContains(response, 'Dr. Rahim Uddin')

    def test_doctor_list_specialization_filter(self):
        make_doctor(name='Dr. Heart',
                    email='heart@clinic.com',
                    specialization='cardiology')
        response = self.client.get(
            reverse('doctor_list'),
            {'specialization': 'cardiology'})
        self.assertContains(response, 'Dr. Heart')
        self.assertNotContains(response, 'Dr. Rahim Uddin')

    def test_doctor_detail_returns_200(self):
        response = self.client.get(
            reverse('doctor_detail', args=[self.doctor.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Karim Hasan')

    def test_doctor_create_via_post(self):
        response = self.client.post(reverse('doctor_create'), {
            'name': 'Dr. Nusrat Jahan',
            'specialization': 'pediatrics',
            'email': 'nusrat@clinic.com', 'phone': '01788888888',
            'consultation_fee': '600.00', 'is_active': 'on'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Doctor.objects.filter(
            email='nusrat@clinic.com').exists())

    def test_doctor_with_appointments_cannot_be_deleted(self):
        response = self.client.post(
            reverse('doctor_delete', args=[self.doctor.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Doctor.objects.filter(pk=self.doctor.pk).exists())

    def test_patient_list_returns_200(self):
        response = self.client.get(reverse('patient_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Karim Hasan')

    def test_patient_detail_returns_200(self):
        response = self.client.get(
            reverse('patient_detail', args=[self.patient.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Viral fever')
        self.assertContains(response, 'Dr. Rahim Uddin')

    def test_patient_create_via_post(self):
        response = self.client.post(reverse('patient_create'), {
            'name': 'Sara Ahmed', 'age': '28',
            'gender': 'female', 'phone': '01799999999',
            'email': 'sara@example.com', 'blood_group': 'A+',
            'address': ''})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Patient.objects.filter(
            name='Sara Ahmed').exists())

    def test_appointment_list_returns_200(self):
        response = self.client.get(reverse('appointment_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Karim Hasan')

    def test_appointment_form_returns_200(self):
        response = self.client.get(reverse('appointment_create'))
        self.assertEqual(response.status_code, 200)

    def test_appointment_detail_returns_200(self):
        response = self.client.get(
            reverse('appointment_detail',
                    args=[self.appointment.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Viral fever')

    def test_appointment_create_via_post(self):
        slot = (timezone.now()
                + timedelta(hours=72)).strftime('%Y-%m-%dT%H:%M')
        response = self.client.post(reverse('appointment_create'),
                                    {
            'doctor': self.doctor.pk,
            'patient': self.patient.pk,
            'scheduled_at': slot, 'status': 'scheduled',
            'reason': 'Headache', 'notes': ''})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Appointment.objects.filter(
            reason='Headache').exists())

    def test_appointment_double_booking_via_post_blocked(self):
        # Truncate the stored slot to the minute, since the
        # datetime-local form input has no seconds.
        slot = self.appointment.scheduled_at.replace(
            second=0, microsecond=0)
        Appointment.objects.filter(
            pk=self.appointment.pk).update(scheduled_at=slot)
        response = self.client.post(reverse('appointment_create'),
                                    {
            'doctor': self.doctor.pk,
            'patient': self.patient.pk,
            'scheduled_at': slot.strftime('%Y-%m-%dT%H:%M'),
            'status': 'scheduled',
            'reason': 'Clash', 'notes': ''})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Appointment.objects.filter(
            reason='Clash').exists())

    def test_appointment_past_via_post_blocked(self):
        slot = (timezone.now()
                - timedelta(hours=2)).strftime('%Y-%m-%dT%H:%M')
        response = self.client.post(reverse('appointment_create'),
                                    {
            'doctor': self.doctor.pk,
            'patient': self.patient.pk,
            'scheduled_at': slot, 'status': 'scheduled',
            'reason': 'Too late', 'notes': ''})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Appointment.objects.filter(
            reason='Too late').exists())

    def test_appointment_mark_completed_via_post(self):
        response = self.client.post(
            reverse('appointment_mark',
                    args=[self.appointment.pk, 'completed']))
        self.assertEqual(response.status_code, 302)
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.status, 'completed')
        self.assertIsNotNone(self.appointment.completed_at)

    def test_completed_appointment_edit_via_post_blocked(self):
        self.appointment.status = 'completed'
        self.appointment.save()
        slot = self.appointment.scheduled_at.strftime(
            '%Y-%m-%dT%H:%M')
        response = self.client.post(
            reverse('appointment_update',
                    args=[self.appointment.pk]), {
                'doctor': self.doctor.pk,
                'patient': self.patient.pk,
                'scheduled_at': slot, 'status': 'completed',
                'reason': 'Changed reason', 'notes': ''})
        self.assertEqual(response.status_code, 200)
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.reason,
                         'Fever and cough')

    def test_completed_appointment_delete_blocked(self):
        self.appointment.status = 'completed'
        self.appointment.save()
        response = self.client.post(
            reverse('appointment_delete',
                    args=[self.appointment.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Appointment.objects.filter(
                pk=self.appointment.pk).exists())

    def test_prescription_list_returns_200(self):
        response = self.client.get(reverse('prescription_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Viral fever')

    def test_prescription_detail_returns_200(self):
        response = self.client.get(
            reverse('prescription_detail',
                    args=[self.prescription.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Paracetamol')

    def test_prescription_create_via_post(self):
        response = self.client.post(
            reverse('prescription_create'), {
                'appointment': self.appointment.pk,
                'patient': self.patient.pk,
                'diagnosis': 'Seasonal flu',
                'medication': 'Napa 500mg',
                'dosage': '1 tablet 3 times daily',
                'treatment': 'Rest for 3 days.',
                'prescribed_date': timezone.localdate().isoformat()})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Prescription.objects.filter(
            diagnosis='Seasonal flu').exists())

    def test_prescription_wrong_patient_via_post_blocked(self):
        other = make_patient(name='Other Person',
                             phone='01700000000')
        response = self.client.post(
            reverse('prescription_create'), {
                'appointment': self.appointment.pk,
                'patient': other.pk,
                'diagnosis': 'Mismatch',
                'medication': 'Nothing',
                'dosage': '', 'treatment': '',
                'prescribed_date': timezone.localdate().isoformat()})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Prescription.objects.filter(
            diagnosis='Mismatch').exists())

    def test_admin_pages_return_200(self):
        self.client.force_login(self.admin)
        for url_name in ('admin:clinic_doctor_changelist',
                         'admin:clinic_patient_changelist',
                         'admin:clinic_appointment_changelist',
                         'admin:clinic_prescription_changelist'):
            response = self.client.get(reverse(url_name))
            self.assertEqual(response.status_code, 200)
        response = self.client.get(
            reverse('admin:clinic_appointment_change',
                    args=[self.appointment.pk]))
        self.assertEqual(response.status_code, 200)
