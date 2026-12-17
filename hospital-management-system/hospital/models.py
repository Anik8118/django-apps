"""Models for the Hospital Management System."""
from datetime import date

from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone

ACTIVE_APPOINTMENT_STATUSES = ('scheduled',)


class Department(models.Model):
    """A hospital department, e.g. Cardiology, Pediatrics, Orthopedics."""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('department_list')

    @property
    def doctor_count(self):
        return self.doctors.count()


class Doctor(models.Model):
    """A doctor working in one department."""
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    department = models.ForeignKey(
        Department, on_delete=models.PROTECT, related_name='doctors')
    specialization = models.CharField(max_length=200)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    available = models.BooleanField(
        default=True,
        help_text='Uncheck when the doctor is on leave or not '
                  'taking new appointments')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return f'Dr. {self.first_name} {self.last_name} ({self.specialization})'

    @property
    def full_name(self):
        return f'Dr. {self.first_name} {self.last_name}'

    def get_absolute_url(self):
        return reverse('doctor_detail', args=[self.pk])

    @property
    def upcoming_appointment_count(self):
        return self.appointments.filter(
            status='scheduled', date__gte=timezone.localdate()).count()


class Patient(models.Model):
    """A registered patient."""
    GENDER_CHOICES = [
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
    ]
    BLOOD_GROUP_CHOICES = [
        ('A+', 'A+'), ('A-', 'A-'), ('B+', 'B+'), ('B-', 'B-'),
        ('AB+', 'AB+'), ('AB-', 'AB-'), ('O+', 'O+'), ('O-', 'O-'),
    ]
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    date_of_birth = models.DateField()
    gender = models.CharField(
        max_length=10, choices=GENDER_CHOICES, default='male')
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    blood_group = models.CharField(
        max_length=3, choices=BLOOD_GROUP_CHOICES, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return f'{self.first_name} {self.last_name}'

    def get_absolute_url(self):
        return reverse('patient_detail', args=[self.pk])

    def clean(self):
        if self.date_of_birth and self.date_of_birth > date.today():
            raise ValidationError(
                {'date_of_birth': 'Date of birth cannot be in the future.'})

    @property
    def age(self):
        today = date.today()
        years = today.year - self.date_of_birth.year
        if (today.month, today.day) < (self.date_of_birth.month,
                                       self.date_of_birth.day):
            years -= 1
        return years


class Appointment(models.Model):
    """One appointment: a patient sees a doctor on a date at a time."""
    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('no_show', 'No Show'),
    ]
    patient = models.ForeignKey(
        Patient, on_delete=models.CASCADE, related_name='appointments')
    doctor = models.ForeignKey(
        Doctor, on_delete=models.PROTECT, related_name='appointments')
    date = models.DateField()
    time = models.TimeField()
    status = models.CharField(
        max_length=10, choices=STATUS_CHOICES, default='scheduled')
    reason = models.CharField(
        max_length=200, help_text='Reason for the visit, e.g. fever, check-up')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['date', 'time']
        constraints = [
            # One active slot per doctor: cancelled appointments free
            # the slot again, so they are excluded from the constraint.
            models.UniqueConstraint(
                fields=['doctor', 'date', 'time'],
                condition=models.Q(status__in=('scheduled', 'completed',
                                               'no_show')),
                name='unique_active_doctor_slot'),
        ]

    def __str__(self):
        return (f'{self.patient} with {self.doctor.full_name} — '
                f'{self.date} {self.time} ({self.get_status_display()})')

    def get_absolute_url(self):
        return reverse('appointment_detail', args=[self.pk])

    @property
    def is_active(self):
        return self.status == 'scheduled'

    def clean(self):
        # An appointment cannot be booked in the past.
        if self.date:
            if self.date < timezone.localdate():
                raise ValidationError(
                    {'date': 'Appointment date cannot be in the past.'})
            if (self.date == timezone.localdate() and self.time
                    and self.time < timezone.localtime().time()):
                raise ValidationError(
                    {'time': 'Appointment time cannot be in the past.'})
        # No double-booking: the same doctor cannot have two active
        # appointments at the same date and time.
        if self.doctor_id and self.date and self.time:
            clash = Appointment.objects.filter(
                doctor_id=self.doctor_id, date=self.date, time=self.time,
            ).exclude(status='cancelled')
            if self.pk:
                clash = clash.exclude(pk=self.pk)
            if clash.exists():
                raise ValidationError(
                    'This doctor already has an appointment at this '
                    'date and time.')
        # An unavailable doctor cannot take new appointments.
        if (self.doctor_id and self.pk is None
                and not Doctor.objects.filter(
                    pk=self.doctor_id, available=True).exists()):
            raise ValidationError(
                {'doctor': f'{self.doctor} is not available for new '
                 'appointments right now.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
