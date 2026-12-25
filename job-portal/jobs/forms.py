"""Forms for the Job Portal."""
from django import forms

from .models import Application, Category, Company, Job


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'description']


class CompanyForm(forms.ModelForm):
    class Meta:
        model = Company
        fields = ['name', 'website', 'location', 'description']


class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = ['title', 'description', 'company', 'category',
                  'location', 'salary_min', 'salary_max',
                  'job_type', 'application_deadline', 'is_active']
        widgets = {
            'application_deadline': forms.DateInput(
                attrs={'type': 'date'}),
        }


class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ['job', 'applicant_name', 'applicant_email',
                  'applicant_phone', 'resume_link', 'resume_text',
                  'cover_letter', 'status']
        widgets = {
            'resume_text': forms.Textarea(attrs={'rows': 6}),
            'cover_letter': forms.Textarea(attrs={'rows': 6}),
        }

    def __init__(self, *args, job=None, **kwargs):
        super().__init__(*args, **kwargs)
        if job is not None:
            self.fields['job'].initial = job
