"""Models for the Job Portal."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Category(models.Model):
    """A job category, e.g. Software Development, Marketing."""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'categories'

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('category_detail', args=[self.pk])

    @property
    def job_count(self):
        return self.jobs.count()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Company(models.Model):
    """An employer posting jobs on the portal."""
    name = models.CharField(max_length=150, unique=True)
    website = models.URLField(
        blank=True, help_text='Company website, e.g. '
        'https://example.com')
    location = models.CharField(
        max_length=150, help_text='City, e.g. Dhaka')
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'companies'

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('company_detail', args=[self.pk])

    @property
    def job_count(self):
        return self.jobs.count()

    @property
    def active_job_count(self):
        return self.jobs.filter(is_active=True).count()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Job(models.Model):
    """One job posting from a company in a category."""
    JOB_TYPE_CHOICES = [
        ('full_time', 'Full-time'),
        ('part_time', 'Part-time'),
        ('remote', 'Remote'),
        ('contract', 'Contract'),
    ]
    title = models.CharField(
        max_length=200, help_text='e.g. Junior Software Engineer')
    description = models.TextField(
        help_text='What the role involves')
    company = models.ForeignKey(
        Company, on_delete=models.PROTECT, related_name='jobs')
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name='jobs')
    location = models.CharField(
        max_length=150, help_text='City or "Remote", e.g. Dhaka')
    salary_min = models.DecimalField(
        max_digits=12, decimal_places=2, blank=True, null=True,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Minimum monthly salary in BDT (optional)')
    salary_max = models.DecimalField(
        max_digits=12, decimal_places=2, blank=True, null=True,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Maximum monthly salary in BDT (optional)')
    job_type = models.CharField(
        max_length=20, choices=JOB_TYPE_CHOICES,
        default='full_time')
    application_deadline = models.DateField(
        help_text='Last date to apply')
    is_active = models.BooleanField(
        default=True,
        help_text='Uncheck to close the posting without deleting it')
    posted_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-posted_date']

    def __str__(self):
        return f'{self.title} — {self.company.name}'

    def get_absolute_url(self):
        return reverse('job_detail', args=[self.pk])

    @property
    def application_count(self):
        return self.applications.count()

    @property
    def is_deadline_passed(self):
        return self.application_deadline < timezone.localdate()

    @property
    def is_open(self):
        """Still accepting applications."""
        return self.is_active and not self.is_deadline_passed

    @property
    def days_left(self):
        """Days until the deadline (negative once it has passed)."""
        return (self.application_deadline
                - timezone.localdate()).days

    @property
    def salary_display(self):
        if self.salary_min is not None and self.salary_max is not None:
            return f'৳{self.salary_min:,.0f} – ৳{self.salary_max:,.0f}'
        if self.salary_min is not None:
            return f'৳{self.salary_min:,.0f}+'
        if self.salary_max is not None:
            return f'Up to ৳{self.salary_max:,.0f}'
        return 'Negotiable'

    def clean(self):
        if self.salary_min is not None and self.salary_max is not None \
                and self.salary_max < self.salary_min:
            raise ValidationError(
                'Maximum salary cannot be less than minimum salary.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Application(models.Model):
    """One applicant's application for one job.

    An applicant (identified by email) can apply to the same
    job only once, and cannot apply after the deadline.
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('reviewed', 'Reviewed'),
        ('shortlisted', 'Shortlisted'),
        ('rejected', 'Rejected'),
    ]
    job = models.ForeignKey(
        Job, on_delete=models.CASCADE, related_name='applications')
    applicant_name = models.CharField(max_length=150)
    applicant_email = models.EmailField()
    applicant_phone = models.CharField(max_length=20)
    resume_link = models.URLField(
        blank=True,
        help_text='Link to the CV/resume, e.g. a Google Drive link')
    resume_text = models.TextField(
        blank=True,
        help_text='Or paste the CV/resume text here')
    cover_letter = models.TextField(blank=True)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='pending')
    applied_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-applied_at']
        unique_together = ('job', 'applicant_email')

    def __str__(self):
        return (f'{self.applicant_name} — {self.job.title} '
                f'({self.get_status_display()})')

    def get_absolute_url(self):
        return reverse('application_detail', args=[self.pk])

    def clean(self):
        if not self.job_id:
            return
        # A resume must be given as a link or as pasted text.
        if not self.resume_link and not self.resume_text.strip():
            raise ValidationError(
                'Give a resume link or paste the resume text.')
        if self._state.adding:
            # No new applications after the deadline.
            if self.job.is_deadline_passed:
                raise ValidationError(
                    'The application deadline for this job has '
                    'passed.')
            # The job must still be open.
            if not self.job.is_active:
                raise ValidationError(
                    'This job posting is closed — it is not '
                    'accepting applications.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
