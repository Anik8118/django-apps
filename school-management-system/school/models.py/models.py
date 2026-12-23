"""Models for the School Management System."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone


def grade_for_percentage(percentage):
    """Grade letter for a percentage (0-100)."""
    if percentage >= 80:
        return 'A+'
    if percentage >= 70:
        return 'A'
    if percentage >= 60:
        return 'B'
    if percentage >= 50:
        return 'C'
    if percentage >= 40:
        return 'D'
    return 'F'


class SchoolClass(models.Model):
    """A class with a section, e.g. Class 6 — Section A."""
    name = models.CharField(
        max_length=50, help_text='e.g. Class 6, Class 10')
    section = models.CharField(
        max_length=10, default='A',
        help_text='Section, e.g. A, B')
    room_number = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name', 'section']
        unique_together = ('name', 'section')
        verbose_name_plural = 'classes'

    def __str__(self):
        return f'{self.name} — Section {self.section}'

    def get_absolute_url(self):
        return reverse('class_detail', args=[self.pk])

    @property
    def student_count(self):
        return self.students.count()

    @property
    def teacher_count(self):
        return self.teachers.count()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Subject(models.Model):
    """A subject taught at the school, e.g. Mathematics."""
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(
        max_length=20, unique=True,
        help_text='Short code, e.g. MAT-101')
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.code})'

    def get_absolute_url(self):
        return reverse('subject_list')

    @property
    def teacher_count(self):
        return self.teachers.count()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Teacher(models.Model):
    """A teacher at the school."""
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    subject = models.ForeignKey(
        Subject, on_delete=models.SET_NULL, related_name='teachers',
        blank=True, null=True,
        help_text='Main subject taught')
    qualification = models.CharField(
        max_length=200,
        help_text='e.g. B.Sc. in Mathematics, M.Ed.')
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    joining_date = models.DateField(default=timezone.now)
    classes = models.ManyToManyField(
        SchoolClass, related_name='teachers', blank=True,
        help_text='Classes this teacher teaches')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return f'{self.first_name} {self.last_name}'

    def get_absolute_url(self):
        return reverse('teacher_detail', args=[self.pk])

    @property
    def full_name(self):
        return str(self)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Student(models.Model):
    """A student enrolled at the school."""
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    admission_number = models.CharField(
        max_length=20, unique=True,
        help_text='Unique admission / roll number, e.g. ADM-2026-001')
    school_class = models.ForeignKey(
        SchoolClass, on_delete=models.PROTECT,
        related_name='students')
    admission_date = models.DateField(default=timezone.now)
    date_of_birth = models.DateField(blank=True, null=True)
    guardian_name = models.CharField(max_length=150)
    guardian_phone = models.CharField(max_length=20)
    guardian_email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['school_class', 'last_name', 'first_name']

    def __str__(self):
        return f'{self.first_name} {self.last_name}'

    def get_absolute_url(self):
        return reverse('student_detail', args=[self.pk])

    @property
    def full_name(self):
        return str(self)

    @property
    def attendance_percentage(self):
        """Percentage of marked days the student was present
        (late counts as present). None when nothing is marked."""
        records = self.attendance_records.all()
        total = records.count()
        if total == 0:
            return None
        present = records.filter(
            status__in=['present', 'late']).count()
        return round(present * 100 / total, 1)

    @property
    def total_fees_due(self):
        total = Decimal('0.00')
        for fee in self.fees.all():
            total += fee.balance_due
        return total

    @property
    def total_fees_paid(self):
        total = Decimal('0.00')
        for fee in self.fees.all():
            total += fee.amount_paid
        return total

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Attendance(models.Model):
    """One student's attendance on one day."""
    STATUS_CHOICES = [
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('late', 'Late'),
    ]
    student = models.ForeignKey(
        Student, on_delete=models.CASCADE,
        related_name='attendance_records')
    date = models.DateField(default=timezone.now)
    status = models.CharField(
        max_length=10, choices=STATUS_CHOICES, default='present')
    remarks = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', 'student__last_name']
        # A student can have only one attendance record per day.
        unique_together = ('student', 'date')

    def __str__(self):
        return (f'{self.student} — {self.date} '
                f'({self.get_status_display()})')

    def get_absolute_url(self):
        return reverse('attendance_list')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Exam(models.Model):
    """An exam for one subject in one class."""
    name = models.CharField(
        max_length=150, help_text='e.g. Mid-Term Exam 2026')
    subject = models.ForeignKey(
        Subject, on_delete=models.PROTECT, related_name='exams')
    school_class = models.ForeignKey(
        SchoolClass, on_delete=models.PROTECT,
        related_name='exams')
    exam_date = models.DateField(default=timezone.now)
    total_marks = models.PositiveIntegerField(
        default=100, validators=[MinValueValidator(1)],
        help_text='Maximum marks for this exam')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-exam_date', 'name']

    def __str__(self):
        return f'{self.name} — {self.subject.name} ({self.school_class})'

    def get_absolute_url(self):
        return reverse('exam_detail', args=[self.pk])

    @property
    def result_count(self):
        return self.results.count()

    @property
    def average_marks(self):
        results = self.results.all()
        if not results:
            return None
        return round(
            sum(r.marks_obtained for r in results) / results.count(),
            1)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Result(models.Model):
    """One student's marks in one exam. The grade is worked out
    automatically from the percentage."""
    exam = models.ForeignKey(
        Exam, on_delete=models.CASCADE, related_name='results')
    student = models.ForeignKey(
        Student, on_delete=models.CASCADE, related_name='results')
    marks_obtained = models.DecimalField(
        max_digits=5, decimal_places=2,
        validators=[MinValueValidator(Decimal('0')),
                    MaxValueValidator(Decimal('100'))],
        help_text='Marks from 0 to 100')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-exam__exam_date', 'student__last_name']
        # A student has only one result per exam.
        unique_together = ('exam', 'student')

    def __str__(self):
        return (f'{self.student} — {self.exam.name}: '
                f'{self.marks_obtained}/{self.exam.total_marks}')

    def get_absolute_url(self):
        return reverse('exam_detail', args=[self.exam_id])

    @property
    def percentage(self):
        if not self.exam_id or not self.exam.total_marks:
            return None
        return round(
            float(self.marks_obtained) / self.exam.total_marks * 100,
            1)

    @property
    def grade(self):
        """Grade letter, auto-calculated from the percentage."""
        if self.percentage is None:
            return None
        return grade_for_percentage(self.percentage)

    @property
    def passed(self):
        return self.grade not in (None, 'F')

    def clean(self):
        if self.exam_id and self.marks_obtained is not None:
            if self.marks_obtained > self.exam.total_marks:
                raise ValidationError(
                    f'Marks ({self.marks_obtained}) cannot be more '
                    f'than the exam total ({self.exam.total_marks}).')
            if self.student_id:
                # The student must belong to the exam's class.
                student = Student.objects.filter(
                    pk=self.student_id).first()
                if student is not None and \
                        student.school_class_id != \
                        self.exam.school_class_id:
                    raise ValidationError(
                        f'{student} is in {student.school_class}, '
                        f'but this exam is for '
                        f'{self.exam.school_class}.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Fee(models.Model):
    """A fee charged to a student, with how much has been paid."""
    FEE_TYPE_CHOICES = [
        ('tuition', 'Tuition Fee'),
        ('admission', 'Admission Fee'),
        ('exam', 'Exam Fee'),
        ('transport', 'Transport Fee'),
        ('library', 'Library Fee'),
        ('other', 'Other Fee'),
    ]
    student = models.ForeignKey(
        Student, on_delete=models.CASCADE, related_name='fees')
    fee_type = models.CharField(
        max_length=20, choices=FEE_TYPE_CHOICES, default='tuition')
    amount = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Total fee amount in BDT')
    amount_paid = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Amount paid so far in BDT')
    due_date = models.DateField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-due_date', '-pk']

    def __str__(self):
        return (f'{self.get_fee_type_display()} — {self.student} '
                f'(৳{self.amount_paid} / ৳{self.amount})')

    def get_absolute_url(self):
        return reverse('fee_list')

    @property
    def balance_due(self):
        return self.amount - self.amount_paid

    @property
    def status(self):
        """Paid, Partially Paid or Due — worked out from the
        amounts, never stored."""
        if self.amount_paid >= self.amount:
            return 'paid'
        if self.amount_paid > 0:
            return 'partial'
        return 'due'

    @property
    def status_display(self):
        return {
            'paid': 'Paid',
            'partial': 'Partially Paid',
            'due': 'Due',
        }[self.status]

    @property
    def is_overdue(self):
        return (self.status != 'paid'
                and self.due_date < timezone.localdate())

    def clean(self):
        # A student can never pay more than the fee amount.
        if self.amount is not None and self.amount_paid is not None \
                and self.amount_paid > self.amount:
            raise ValidationError(
                f'Paid amount (৳{self.amount_paid}) cannot be more '
                f'than the fee amount (৳{self.amount}).')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
