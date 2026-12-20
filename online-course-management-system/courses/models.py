"""Models for the Online Course Management System."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse

# Enrollments in these statuses count towards revenue.
REVENUE_STATUSES = ('active',)
ACTIVE_STATUSES = ('active',)


class Category(models.Model):
    """A subject area that groups courses, e.g. Programming."""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'categories'

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('category_list')

    @property
    def course_count(self):
        return self.courses.count()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Course(models.Model):
    """A course students can enroll in."""
    STATUS_CHOICES = [
        ('published', 'Published'),
        ('draft', 'Draft'),
    ]
    title = models.CharField(max_length=200)
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name='courses')
    instructor = models.CharField(max_length=100)
    price = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Course price in BDT; 0.00 means free')
    duration = models.CharField(
        max_length=50, help_text='e.g. 8 weeks, 20 hours')
    status = models.CharField(
        max_length=10, choices=STATUS_CHOICES, default='draft')
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['title']

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('course_detail', args=[self.pk])

    @property
    def is_published(self):
        return self.status == 'published'

    @property
    def enrollment_count(self):
        return self.enrollments.count()

    @property
    def active_enrollment_count(self):
        return self.enrollments.filter(status='active').count()

    @property
    def lesson_count(self):
        return self.lessons.count()

    @property
    def total_lesson_minutes(self):
        return sum(
            lesson.duration_minutes for lesson in self.lessons.all())

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Student(models.Model):
    """A student who enrolls in courses."""
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    email = models.EmailField(unique=True)
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return f'{self.first_name} {self.last_name}'

    def get_absolute_url(self):
        return reverse('student_detail', args=[self.pk])

    @property
    def enrollment_count(self):
        return self.enrollments.count()

    @property
    def total_spent(self):
        """Total of the prices of courses with active enrollments."""
        total = Decimal('0.00')
        for enrollment in self.enrollments.filter(
                status__in=REVENUE_STATUSES).select_related('course'):
            total += enrollment.course.price
        return total

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Enrollment(models.Model):
    """A student's enrollment in one course."""
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('dropped', 'Dropped'),
    ]
    student = models.ForeignKey(
        Student, on_delete=models.PROTECT, related_name='enrollments')
    course = models.ForeignKey(
        Course, on_delete=models.PROTECT, related_name='enrollments')
    enrolled_date = models.DateField(auto_now_add=True)
    status = models.CharField(
        max_length=10, choices=STATUS_CHOICES, default='active')
    progress = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text='Course progress as a percentage (0-100)')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-enrolled_date', '-pk']
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'course'],
                name='unique_student_course_enrollment'),
        ]

    def __str__(self):
        return f'{self.student} enrolled in {self.course}'

    def get_absolute_url(self):
        return reverse('enrollment_detail', args=[self.pk])

    @property
    def is_active(self):
        return self.status in ACTIVE_STATUSES

    def clean(self):
        # A student cannot enroll in the same course twice.
        if self.student_id and self.course_id:
            duplicates = Enrollment.objects.filter(
                student_id=self.student_id, course_id=self.course_id)
            if self.pk:
                duplicates = duplicates.exclude(pk=self.pk)
            if duplicates.exists():
                raise ValidationError(
                    f'{self.student} is already enrolled in '
                    f'{self.course}.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def complete(self):
        """Mark an active enrollment as completed at 100% progress."""
        if self.status != 'active':
            raise ValidationError(
                'Only an active enrollment can be completed '
                f'(this enrollment is {self.get_status_display()}).')
        self.status = 'completed'
        self.progress = 100
        self.save()

    def drop(self):
        """Drop an active enrollment. The enrollment stays on record,
        so the student still cannot enroll in the same course
        twice — re-enrollment needs the dropped record deleted
        first."""
        if self.status != 'active':
            raise ValidationError(
                'Only an active enrollment can be dropped '
                f'(this enrollment is {self.get_status_display()}).')
        self.status = 'dropped'
        self.save()


class Lesson(models.Model):
    """One lesson inside a course."""
    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name='lessons')
    title = models.CharField(max_length=200)
    order = models.PositiveIntegerField(
        default=1, validators=[MinValueValidator(1)],
        help_text='Lesson number inside the course')
    duration_minutes = models.PositiveIntegerField(
        default=0, validators=[MinValueValidator(0)],
        help_text='Lesson length in minutes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['course', 'order']

    def __str__(self):
        return (f'{self.course.title} — Lesson {self.order}: '
                f'{self.title}')

    def get_absolute_url(self):
        return reverse('course_detail', args=[self.course_id])

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
