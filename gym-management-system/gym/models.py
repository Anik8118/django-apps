"""Models for the Gym Management System."""
import calendar
from datetime import date, timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone


def add_months(start, months):
    """Return the date `months` months after `start`, clamping the
    day to the last day of the target month when needed."""
    month = start.month - 1 + months
    year = start.year + month // 12
    month = month % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


class MembershipPlan(models.Model):
    """A membership plan members subscribe to, e.g. Monthly."""
    name = models.CharField(max_length=100, unique=True)
    duration_months = models.PositiveIntegerField(
        default=1, validators=[MinValueValidator(1)],
        help_text='How long one subscription lasts, in months')
    fee = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Plan fee in BDT; 0.00 means a free plan')
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['fee', 'name']

    def __str__(self):
        return f'{self.name} — ৳{self.fee} / {self.duration_months} mo'

    def get_absolute_url(self):
        return reverse('plan_list')

    @property
    def member_count(self):
        return self.memberships.count()

    @property
    def active_member_count(self):
        return self.memberships.filter(status='active').count()

    def end_date_for(self, start_date):
        """End date of a subscription starting on `start_date`:
        the day before the same date `duration_months` later."""
        return add_months(start_date, self.duration_months) - timedelta(
            days=1)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Trainer(models.Model):
    """A trainer who runs gym classes."""
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    email = models.EmailField(unique=True)
    specialization = models.CharField(
        max_length=100, help_text='e.g. Strength, Yoga, Cardio')
    hire_date = models.DateField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return f'{self.first_name} {self.last_name}'

    def get_absolute_url(self):
        return reverse('trainer_detail', args=[self.pk])

    @property
    def class_count(self):
        return self.classes.count()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Member(models.Model):
    """A gym member."""
    GENDER_CHOICES = [
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
    ]
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    email = models.EmailField(unique=True)
    date_of_birth = models.DateField(blank=True, null=True)
    gender = models.CharField(
        max_length=10, choices=GENDER_CHOICES, default='male')
    address = models.TextField(blank=True)
    joined_date = models.DateField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return f'{self.first_name} {self.last_name}'

    def get_absolute_url(self):
        return reverse('member_detail', args=[self.pk])

    @property
    def age(self):
        if not self.date_of_birth:
            return None
        today = timezone.localdate()
        return (today.year - self.date_of_birth.year
                - ((today.month, today.day)
                   < (self.date_of_birth.month,
                      self.date_of_birth.day)))

    @property
    def active_membership(self):
        """The member's currently active membership, if any."""
        today = timezone.localdate()
        return self.memberships.filter(
            status='active', start_date__lte=today,
            end_date__gte=today).order_by('-end_date').first()

    @property
    def has_active_membership(self):
        return self.active_membership is not None

    @property
    def membership_status(self):
        if self.has_active_membership:
            return 'Active'
        if self.memberships.filter(status='active').exists():
            return 'Expired'
        if self.memberships.exists():
            return 'Cancelled'
        return 'No membership'

    @property
    def total_paid(self):
        total = Decimal('0.00')
        for payment in self.memberships.all():
            total += payment.amount_paid
        return total

    def clean(self):
        if self.date_of_birth and self.date_of_birth > timezone.localdate():
            raise ValidationError(
                'Date of birth cannot be in the future.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Membership(models.Model):
    """A member's subscription to a plan for a date range."""
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('expired', 'Expired'),
        ('cancelled', 'Cancelled'),
    ]
    member = models.ForeignKey(
        Member, on_delete=models.PROTECT, related_name='memberships')
    plan = models.ForeignKey(
        MembershipPlan, on_delete=models.PROTECT,
        related_name='memberships')
    start_date = models.DateField(default=timezone.now)
    end_date = models.DateField(
        blank=True, null=True,
        help_text='Leave blank to auto-calculate from the plan')
    status = models.CharField(
        max_length=10, choices=STATUS_CHOICES, default='active')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-start_date', '-pk']

    def __str__(self):
        return (f'{self.member} — {self.plan.name} '
                f'({self.start_date} to {self.end_date})')

    def get_absolute_url(self):
        return reverse('membership_detail', args=[self.pk])

    @property
    def fee(self):
        return self.plan.fee

    @property
    def is_active(self):
        today = timezone.localdate()
        return (self.status == 'active'
                and self.start_date <= today <= self.end_date)

    @property
    def is_expired(self):
        today = timezone.localdate()
        return self.status == 'active' and self.end_date < today

    @property
    def days_left(self):
        if not self.is_active:
            return 0
        return (self.end_date - timezone.localdate()).days

    @property
    def amount_paid(self):
        total = Decimal('0.00')
        for payment in self.payments.filter(status='paid'):
            total += payment.amount
        return total

    @property
    def balance_due(self):
        return max(self.fee - self.amount_paid, Decimal('0.00'))

    @property
    def is_fully_paid(self):
        return self.balance_due == Decimal('0.00')

    def clean(self):
        if self.start_date and self.end_date:
            if self.end_date <= self.start_date:
                raise ValidationError(
                    'End date must be after the start date.')
        # A member cannot hold two overlapping memberships at once
        # (cancelled ones do not count).
        if self.member_id and self.start_date and self.end_date:
            overlapping = Membership.objects.filter(
                member_id=self.member_id,
                status__in=('active', 'expired'),
                start_date__lte=self.end_date,
                end_date__gte=self.start_date)
            if self.pk:
                overlapping = overlapping.exclude(pk=self.pk)
            if overlapping.exists():
                raise ValidationError(
                    f'{self.member} already has a membership '
                    'overlapping this date range.')

    def save(self, *args, **kwargs):
        if self.start_date and not self.end_date and self.plan_id:
            self.end_date = self.plan.end_date_for(self.start_date)
        self.full_clean()
        super().save(*args, **kwargs)

    def expire(self):
        """Mark an active membership expired (e.g. past its end
        date)."""
        if self.status != 'active':
            raise ValidationError(
                'Only an active membership can be expired '
                f'(this membership is {self.get_status_display()}).')
        self.status = 'expired'
        self.save()

    def cancel(self):
        """Cancel an active membership."""
        if self.status != 'active':
            raise ValidationError(
                'Only an active membership can be cancelled '
                f'(this membership is {self.get_status_display()}).')
        self.status = 'cancelled'
        self.save()

    def renew(self):
        """Start a fresh membership on the same plan, beginning the
        day after this one ends. The old membership must be active
        or expired."""
        if self.status == 'cancelled':
            raise ValidationError(
                'A cancelled membership cannot be renewed.')
        start = self.end_date + timedelta(days=1)
        return Membership.objects.create(
            member=self.member, plan=self.plan, start_date=start)


class GymClass(models.Model):
    """A recurring class, e.g. Morning Yoga on Mondays."""
    DAY_CHOICES = [
        (0, 'Monday'),
        (1, 'Tuesday'),
        (2, 'Wednesday'),
        (3, 'Thursday'),
        (4, 'Friday'),
        (5, 'Saturday'),
        (6, 'Sunday'),
    ]
    name = models.CharField(max_length=100)
    trainer = models.ForeignKey(
        Trainer, on_delete=models.PROTECT, related_name='classes')
    day_of_week = models.PositiveSmallIntegerField(choices=DAY_CHOICES)
    start_time = models.TimeField()
    end_time = models.TimeField()
    capacity = models.PositiveIntegerField(
        default=20, validators=[MinValueValidator(1)],
        help_text='Maximum number of members per class')
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['day_of_week', 'start_time', 'name']

    def __str__(self):
        return (f'{self.name} — {self.get_day_of_week_display()} '
                f'{self.start_time:%H:%M}')

    def get_absolute_url(self):
        return reverse('class_detail', args=[self.pk])

    @property
    def booked_count(self):
        return self.bookings.filter(status='booked').count()

    @property
    def spots_left(self):
        return max(self.capacity - self.booked_count, 0)

    @property
    def is_full(self):
        return self.booked_count >= self.capacity

    @property
    def is_today(self):
        return self.day_of_week == timezone.localdate().weekday()

    def clean(self):
        if self.start_time and self.end_time:
            if self.end_time <= self.start_time:
                raise ValidationError(
                    'End time must be after the start time.')
        # A trainer cannot run two overlapping classes on the same
        # day of the week.
        if (self.trainer_id is not None
                and self.day_of_week is not None
                and self.start_time and self.end_time):
            clashes = GymClass.objects.filter(
                trainer_id=self.trainer_id,
                day_of_week=self.day_of_week,
                start_time__lt=self.end_time,
                end_time__gt=self.start_time)
            if self.pk:
                clashes = clashes.exclude(pk=self.pk)
            if clashes.exists():
                clash = clashes.first()
                raise ValidationError(
                    f'{self.trainer} already runs "{clash.name}" '
                    f'at an overlapping time on '
                    f'{self.get_day_of_week_display()}s.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class ClassBooking(models.Model):
    """A member's booking for one class."""
    STATUS_CHOICES = [
        ('booked', 'Booked'),
        ('cancelled', 'Cancelled'),
        ('attended', 'Attended'),
    ]
    member = models.ForeignKey(
        Member, on_delete=models.PROTECT, related_name='bookings')
    gym_class = models.ForeignKey(
        GymClass, on_delete=models.PROTECT, related_name='bookings')
    booked_date = models.DateField(auto_now_add=True)
    status = models.CharField(
        max_length=10, choices=STATUS_CHOICES, default='booked')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-booked_date', '-pk']
        constraints = [
            models.UniqueConstraint(
                fields=['member', 'gym_class'],
                name='unique_member_class_booking'),
        ]

    def __str__(self):
        return f'{self.member} booked {self.gym_class.name}'

    def get_absolute_url(self):
        return reverse('booking_detail', args=[self.pk])

    @property
    def is_active(self):
        return self.status == 'booked'

    def clean(self):
        # A member needs an active membership to book a class.
        if self.member_id and self.status == 'booked':
            member = Member.objects.filter(pk=self.member_id).first()
            if member and not member.has_active_membership:
                raise ValidationError(
                    f'{member} has no active membership, so they '
                    'cannot book a class.')
        # A class that is already full cannot take another booking.
        if self.gym_class_id and self.status == 'booked':
            gym_class = GymClass.objects.filter(
                pk=self.gym_class_id).first()
            if gym_class:
                others = gym_class.bookings.filter(status='booked')
                if self.pk:
                    others = others.exclude(pk=self.pk)
                if others.count() >= gym_class.capacity:
                    raise ValidationError(
                        f'"{gym_class.name}" is full '
                        f'(capacity {gym_class.capacity}).')
        # A member cannot book the same class twice.
        if self.member_id and self.gym_class_id:
            duplicates = ClassBooking.objects.filter(
                member_id=self.member_id,
                gym_class_id=self.gym_class_id)
            if self.pk:
                duplicates = duplicates.exclude(pk=self.pk)
            if duplicates.exists():
                raise ValidationError(
                    f'{self.member} already has a booking for '
                    f'"{self.gym_class.name}".')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def cancel(self):
        """Cancel a booked class."""
        if self.status != 'booked':
            raise ValidationError(
                'Only a booked class can be cancelled '
                f'(this booking is {self.get_status_display()}).')
        self.status = 'cancelled'
        self.save()

    def mark_attended(self):
        """Mark a booked class as attended."""
        if self.status != 'booked':
            raise ValidationError(
                'Only a booked class can be marked attended '
                f'(this booking is {self.get_status_display()}).')
        self.status = 'attended'
        self.save()


class Payment(models.Model):
    """A payment towards a membership's fee."""
    METHOD_CHOICES = [
        ('cash', 'Cash'),
        ('bkash', 'bKash'),
        ('card', 'Card'),
        ('bank', 'Bank Transfer'),
    ]
    STATUS_CHOICES = [
        ('paid', 'Paid'),
        ('pending', 'Pending'),
        ('failed', 'Failed'),
    ]
    membership = models.ForeignKey(
        Membership, on_delete=models.PROTECT, related_name='payments')
    amount = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text='Payment amount in BDT')
    payment_date = models.DateField(default=timezone.now)
    method = models.CharField(
        max_length=10, choices=METHOD_CHOICES, default='cash')
    status = models.CharField(
        max_length=10, choices=STATUS_CHOICES, default='paid')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-payment_date', '-pk']

    def __str__(self):
        return (f'৳{self.amount} for {self.membership.member} '
                f'({self.get_status_display()})')

    def get_absolute_url(self):
        return reverse('membership_detail',
                       args=[self.membership_id])

    def clean(self):
        if self.membership_id and self.status == 'paid':
            membership = Membership.objects.filter(
                pk=self.membership_id).first()
            if membership:
                others = membership.payments.filter(status='paid')
                if self.pk:
                    others = others.exclude(pk=self.pk)
                already_paid = sum(
                    (p.amount for p in others), Decimal('0.00'))
                amount = Decimal(str(self.amount))
                if already_paid + amount > membership.fee:
                    raise ValidationError(
                        f'This payment would exceed the membership '
                        f'fee of ৳{membership.fee} '
                        f'(already paid ৳{already_paid}).')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def mark_paid(self):
        """Mark a pending payment as paid."""
        if self.status != 'pending':
            raise ValidationError(
                'Only a pending payment can be marked paid '
                f'(this payment is {self.get_status_display()}).')
        self.status = 'paid'
        self.save()
