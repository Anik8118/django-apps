"""Forms for the Gym Management System."""
from django import forms

from .models import (ClassBooking, GymClass, Member, Membership,
                     MembershipPlan, Payment, Trainer)


class MembershipPlanForm(forms.ModelForm):
    class Meta:
        model = MembershipPlan
        fields = ['name', 'duration_months', 'fee', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class TrainerForm(forms.ModelForm):
    class Meta:
        model = Trainer
        fields = ['first_name', 'last_name', 'phone', 'email',
                  'specialization', 'hire_date']
        widgets = {
            'hire_date': forms.DateInput(attrs={'type': 'date'}),
        }


class MemberForm(forms.ModelForm):
    class Meta:
        model = Member
        fields = ['first_name', 'last_name', 'phone', 'email',
                  'date_of_birth', 'gender', 'address']
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'address': forms.Textarea(attrs={'rows': 3}),
        }


class MembershipForm(forms.ModelForm):
    class Meta:
        model = Membership
        fields = ['member', 'plan', 'start_date', 'end_date', 'status']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def clean(self):
        cleaned = super().clean()
        # Fill in the auto-calculated end date here (not only in
        # save) so the model's overlap validation runs while the
        # form is being validated.
        start = cleaned.get('start_date')
        plan = cleaned.get('plan')
        if start and plan and not cleaned.get('end_date'):
            cleaned['end_date'] = plan.end_date_for(start)
        return cleaned


class GymClassForm(forms.ModelForm):
    class Meta:
        model = GymClass
        fields = ['name', 'trainer', 'day_of_week', 'start_time',
                  'end_time', 'capacity', 'description']
        widgets = {
            'start_time': forms.TimeInput(attrs={'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'type': 'time'}),
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class ClassBookingForm(forms.ModelForm):
    class Meta:
        model = ClassBooking
        fields = ['member', 'gym_class', 'status']


class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ['membership', 'amount', 'payment_date', 'method',
                  'status']
        widgets = {
            'payment_date': forms.DateInput(attrs={'type': 'date'}),
        }
