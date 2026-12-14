"""Models for the Employee Management System."""
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Department(models.Model):
    """A department of the company, e.g. Engineering, HR, Sales."""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    location = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('department_list')

    @property
    def employee_count(self):
        return self.employees.count()

    @property
    def active_employee_count(self):
        return self.employees.filter(status='active').count()


class Employee(models.Model):
    """One employee of the company."""
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('on_leave', 'On Leave'),
        ('resigned', 'Resigned'),
    ]
    employee_id = models.CharField(
        max_length=20, unique=True,
        help_text='Unique employee ID, e.g. EMP-001')
    name = models.CharField(max_length=200)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True)
    department = models.ForeignKey(
        Department, on_delete=models.PROTECT, related_name='employees')
    designation = models.CharField(
        max_length=100, help_text='Job title / position, e.g. Software Engineer')
    joining_date = models.DateField(default=timezone.localdate)
    salary = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES,
                              default='active')
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.employee_id}) — {self.designation}'

    def get_absolute_url(self):
        return reverse('employee_detail', args=[self.pk])

    def clean(self):
        if self.salary is not None and self.salary <= 0:
            raise ValidationError(
                {'salary': 'Salary must be greater than zero.'})
        if self.joining_date and self.joining_date > timezone.localdate():
            raise ValidationError(
                {'joining_date': 'Joining date cannot be in the future.'})
