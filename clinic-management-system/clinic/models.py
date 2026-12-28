"""Models for the Clinic Management System."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone


class Doctor(models.Model):
    """A doctor practising at the clinic."""
    SPECIALIZATION_CHOICES = [
        ('general', 'General Physician'),
        ('cardiology', 'Cardiology'),
        ('pediatrics', 'Pediatrics'),
        ('dermatology', 'Dermatology'),
        ('orthopedics', 'Orthopedics'),
        ('dentistry', 'Dentistry'),
        ('ophthalmology', 'Ophthalmology'),
        ('gynecology', 'Gynecology'),
        ('neurology', 'Neurology'),
        ('other', 'Other'),
    ]
    name = models.CharField(max_length=150)
    specialization = models.CharField(
        max_length=20, choices=SPECIALIZATION_CHOICES,
        default='general')
    email = models.EmailField(
        unique=True,
        help_text='One doctor per email address — duplicates '
                  'are not allowed')
    phone = models.CharField(max_length=20)
    consultation_fee = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Consultation fee in BDT')
    is_active = models.BooleanField(
        default=True,
        help_text='Only active doctors can take new '
                  'appointments')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return (f'{self.name} — '
                f'{self.get_specialization_display()}')

    def get_absolute_url(self):
        return reverse('doctor_detail', args=[self.pk])

    @property
    def fee_display(self):
        return f'\u09f3{self.consultation_fee:,.0f}'

    @property
    def appointment_count(self):
        return self.appointments.count()

    @property
    def upcoming_appointment_count(self):
        return self.appointments.filter(
            status='scheduled',
            scheduled_at__gte=timezone.now()).count()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Patient(models.Model):
    """A patient registered at the clinic."""
    GENDER_CHOICES = [
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
    ]
    BLOOD_GROUP_CHOICES = [
        ('A+', 'A+'), ('A-', 'A-'), ('B+', 'B+'), ('B-', 'B-'),
        ('O+', 'O+'), ('O-', 'O-'), ('AB+', 'AB+'),
        ('AB-', 'AB-'),
    ]
    name = models.CharField(max_length=150)
    age = models.PositiveIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(120)],
        help_text='Age in years, 0–120')
    gender = models.CharField(
        max_length=10, choices=GENDER_CHOICES, default='male')
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    blood_group = models.CharField(
        max_length=3, choices=BLOOD_GROUP_CHOICES, blank=True)
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.age})'

    def get_absolute_url(self):
        return reverse('patient_detail', args=[self.pk])

    @property
    def appointment_count(self):
        return self.appointments.count()

    @property
    def prescription_count(self):
        return self.prescriptions.count()

    @property
    def upcoming_appointment_count(self):
        return self.appointments.filter(
            status='scheduled',
            scheduled_at__gte=timezone.now()).count()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Appointment(models.Model):
    """A booked visit between one doctor and one patient.

    Business rules (enforced here and covered by tests):
    - an appointment cannot be booked in the past
    - the same doctor cannot be double-booked at the same
      time (a cancelled appointment frees the slot)
    - only an active doctor can take new appointments
    - a completed appointment is part of the clinic record:
      it cannot be edited or deleted
    """
    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('no_show', 'No Show'),
    ]
    OPEN_STATUSES = ['scheduled']
    doctor = models.ForeignKey(
        Doctor, on_delete=models.PROTECT,
        related_name='appointments')
    patient = models.ForeignKey(
        Patient, on_delete=models.CASCADE,
        related_name='appointments')
    scheduled_at = models.DateTimeField(
        help_text='Date and time of the visit')
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES,
        default='scheduled')
    reason = models.CharField(
        max_length=200, blank=True,
        help_text='e.g. Fever and cough for 3 days')
    notes = models.TextField(blank=True)
    completed_at = models.DateTimeField(
        null=True, blank=True,
        help_text='When the appointment was completed')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['scheduled_at']
        constraints = [
            models.UniqueConstraint(
                fields=['doctor', 'scheduled_at'],
                condition=Q(status__in=['scheduled',
                                        'completed']),
                name='unique_doctor_slot'),
        ]

    def __str__(self):
        return (f'{self.patient.name} with {self.doctor.name} — '
                f'{self.scheduled_at:%d %b %Y, %I:%M %p}')

    def get_absolute_url(self):
        return reverse('appointment_detail', args=[self.pk])

    @property
    def is_open(self):
        return self.status in self.OPEN_STATUSES

    @property
    def is_completed(self):
        return self.status == 'completed'

    @property
    def is_past(self):
        return self.scheduled_at < timezone.now()

    def clean(self):
        if (self.status == 'scheduled' and self.scheduled_at
                and self.scheduled_at < timezone.now()):
            raise ValidationError(
                'An appointment cannot be booked in the past.')
        if self.doctor_id and not self.doctor.is_active:
            raise ValidationError(
                'This doctor is not active — they cannot take '
                'new appointments.')
        if (self.doctor_id and self.scheduled_at
                and self.status in ('scheduled', 'completed')):
            clash = Appointment.objects.filter(
                doctor_id=self.doctor_id,
                scheduled_at=self.scheduled_at,
                status__in=('scheduled', 'completed'))
            if self.pk:
                clash = clash.exclude(pk=self.pk)
            if clash.exists():
                raise ValidationError(
                    'This doctor already has an appointment at '
                    'this time — pick another slot.')

    def save(self, *args, **kwargs):
        if self.pk:
            old = Appointment.objects.filter(pk=self.pk).first()
            if old is not None and old.is_completed:
                # A completed appointment is part of the
                # clinic record: it cannot be edited.
                raise ValidationError(
                    'This appointment is completed — completed '
                    'appointments cannot be edited.')
        if self.is_completed and not self.completed_at:
            self.completed_at = timezone.now()
        self.full_clean()
        super().save(*args, **kwargs)


class Prescription(models.Model):
    """A prescription written for a patient, linked to the
    appointment where it was given.

    Business rules (enforced here and covered by tests):
    - the prescription's patient must be the appointment's
      patient
    - no prescription for a cancelled appointment
    - the prescribed date cannot be in the future
    """
    appointment = models.ForeignKey(
        Appointment, on_delete=models.CASCADE,
        related_name='prescriptions',
        help_text='The visit this prescription belongs to')
    patient = models.ForeignKey(
        Patient, on_delete=models.CASCADE,
        related_name='prescriptions')
    diagnosis = models.CharField(
        max_length=200,
        help_text='e.g. Viral fever')
    medication = models.TextField(
        help_text='Medicines prescribed, one per line')
    dosage = models.CharField(
        max_length=200, blank=True,
        help_text='e.g. 1 tablet twice daily after meals')
    treatment = models.TextField(
        blank=True,
        help_text='Treatment or advice given, e.g. rest, '
                  'plenty of fluids, follow-up in 7 days')
    prescribed_date = models.DateField(
        default=timezone.localdate,
        help_text='Date the prescription was written')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-prescribed_date']

    def __str__(self):
        return (f'{self.diagnosis} — {self.patient.name} '
                f'({self.prescribed_date:%d %b %Y})')

    def get_absolute_url(self):
        return reverse('prescription_detail', args=[self.pk])

    def clean(self):
        if (self.prescribed_date
                and self.prescribed_date
                > timezone.localdate()):
            raise ValidationError(
                'Prescribed date cannot be in the future.')
        if self.appointment_id:
            if self.appointment.status == 'cancelled':
                raise ValidationError(
                    'Cannot write a prescription for a '
                    'cancelled appointment.')
            if (self.patient_id
                    and self.appointment.patient_id
                    != self.patient_id):
                raise ValidationError(
                    'The prescription patient must be the same '
                    'as the appointment patient.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
