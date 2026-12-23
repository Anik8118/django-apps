"""Forms for the School Management System."""
from django import forms

from .models import (Attendance, Exam, Fee, Result, SchoolClass,
                     Student, Subject, Teacher)


class SchoolClassForm(forms.ModelForm):
    class Meta:
        model = SchoolClass
        fields = ['name', 'section', 'room_number']


class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = ['name', 'code', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class TeacherForm(forms.ModelForm):
    class Meta:
        model = Teacher
        fields = ['first_name', 'last_name', 'subject',
                  'qualification', 'phone', 'email', 'joining_date',
                  'classes']
        widgets = {
            'joining_date': forms.DateInput(attrs={'type': 'date'}),
        }


class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ['first_name', 'last_name', 'admission_number',
                  'school_class', 'admission_date', 'date_of_birth',
                  'guardian_name', 'guardian_phone', 'guardian_email',
                  'address']
        widgets = {
            'admission_date': forms.DateInput(attrs={'type': 'date'}),
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'address': forms.Textarea(attrs={'rows': 3}),
        }


class AttendanceForm(forms.ModelForm):
    class Meta:
        model = Attendance
        fields = ['student', 'date', 'status', 'remarks']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
        }


class ExamForm(forms.ModelForm):
    class Meta:
        model = Exam
        fields = ['name', 'subject', 'school_class', 'exam_date',
                  'total_marks']
        widgets = {
            'exam_date': forms.DateInput(attrs={'type': 'date'}),
        }


class ResultForm(forms.ModelForm):
    class Meta:
        model = Result
        fields = ['student', 'marks_obtained']

    def __init__(self, *args, exam=None, **kwargs):
        super().__init__(*args, **kwargs)
        # Only students of the exam's class can get a result.
        if exam is not None:
            self.fields['student'].queryset = \
                Student.objects.filter(
                    school_class=exam.school_class).order_by(
                    'last_name', 'first_name')


class FeeForm(forms.ModelForm):
    class Meta:
        model = Fee
        fields = ['student', 'fee_type', 'amount', 'amount_paid',
                  'due_date']
        widgets = {
            'due_date': forms.DateInput(attrs={'type': 'date'}),
        }
