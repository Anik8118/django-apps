"""Views for the School Management System."""
from decimal import Decimal

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q, Sum
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (AttendanceForm, ExamForm, FeeForm, ResultForm,
                    SchoolClassForm, StudentForm, SubjectForm,
                    TeacherForm)
from .models import (Attendance, Exam, Fee, Result, SchoolClass,
                     Student, Subject, Teacher)


def dashboard(request):
    """Home page: totals, today's attendance and fee summary."""
    today = timezone.localdate()
    month_start = today.replace(day=1)
    todays_attendance = Attendance.objects.filter(date=today)
    fees = Fee.objects.all()
    collected = fees.aggregate(
        total=Sum('amount_paid'))['total'] or Decimal('0.00')
    charged = fees.aggregate(
        total=Sum('amount'))['total'] or Decimal('0.00')
    monthly_collected = fees.filter(
        created_at__date__gte=month_start).aggregate(
        total=Sum('amount_paid'))['total'] or Decimal('0.00')
    context = {
        'total_students': Student.objects.count(),
        'total_teachers': Teacher.objects.count(),
        'total_classes': SchoolClass.objects.count(),
        'total_subjects': Subject.objects.count(),
        'attendance_today': todays_attendance.count(),
        'present_today': todays_attendance.filter(
            status='present').count(),
        'late_today': todays_attendance.filter(
            status='late').count(),
        'absent_today': todays_attendance.filter(
            status='absent').count(),
        'total_fees_charged': charged,
        'total_fees_collected': collected,
        'total_fees_due': charged - collected,
        'monthly_collected': monthly_collected,
        'overdue_fees': Fee.objects.filter(
            due_date__lt=today).exclude(
            amount_paid__gte=models.F('amount')),
        'overdue_count': Fee.objects.filter(
            due_date__lt=today).exclude(
            amount_paid__gte=models.F('amount')).count(),
        'recent_students': Student.objects.select_related(
            'school_class').order_by('-created_at')[:5],
        'upcoming_exams': Exam.objects.select_related(
            'subject', 'school_class').filter(
            exam_date__gte=today).order_by('exam_date')[:5],
        'recent_results': Result.objects.select_related(
            'student', 'exam').order_by('-created_at')[:5],
    }
    return render(request, 'school/dashboard.html', context)


# ---- Classes -----------------------------------------------------

def class_list(request):
    query = request.GET.get('q', '').strip()
    classes = SchoolClass.objects.all()
    if query:
        classes = classes.filter(
            Q(name__icontains=query)
            | Q(section__icontains=query)
            | Q(room_number__icontains=query))
    return render(request, 'school/class_list.html',
                  {'classes': classes, 'query': query})


def class_detail(request, pk):
    school_class = get_object_or_404(SchoolClass, pk=pk)
    students = school_class.students.all()
    teachers = school_class.teachers.all()
    exams = school_class.exams.select_related('subject')
    return render(request, 'school/class_detail.html',
                  {'school_class': school_class,
                   'students': students, 'teachers': teachers,
                   'exams': exams})


def class_create(request):
    form = SchoolClassForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        school_class = form.save()
        messages.success(
            request, f'Class "{school_class}" added.')
        return redirect(school_class)
    return render(request, 'school/class_form.html',
                  {'form': form, 'title': 'Add Class'})


def class_update(request, pk):
    school_class = get_object_or_404(SchoolClass, pk=pk)
    form = SchoolClassForm(request.POST or None,
                           instance=school_class)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request, f'Class "{school_class}" updated.')
        return redirect(school_class)
    return render(request, 'school/class_form.html',
                  {'form': form,
                   'title': f'Edit Class "{school_class}"'})


def class_delete(request, pk):
    school_class = get_object_or_404(SchoolClass, pk=pk)
    if request.method == 'POST':
        name = str(school_class)
        try:
            school_class.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}": it still has students '
                'or exams.')
            return redirect('class_list')
        messages.success(request, f'Class "{name}" deleted.')
        return redirect('class_list')
    return render(request, 'school/class_confirm_delete.html',
                  {'school_class': school_class})


# ---- Subjects ----------------------------------------------------

def subject_list(request):
    query = request.GET.get('q', '').strip()
    subjects = Subject.objects.all()
    if query:
        subjects = subjects.filter(
            Q(name__icontains=query) | Q(code__icontains=query))
    return render(request, 'school/subject_list.html',
                  {'subjects': subjects, 'query': query})


def subject_create(request):
    form = SubjectForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        subject = form.save()
        messages.success(
            request, f'Subject "{subject.name}" added.')
        return redirect('subject_list')
    return render(request, 'school/subject_form.html',
                  {'form': form, 'title': 'Add Subject'})


def subject_update(request, pk):
    subject = get_object_or_404(Subject, pk=pk)
    form = SubjectForm(request.POST or None, instance=subject)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request, f'Subject "{subject.name}" updated.')
        return redirect('subject_list')
    return render(request, 'school/subject_form.html',
                  {'form': form,
                   'title': f'Edit Subject "{subject.name}"'})


def subject_delete(request, pk):
    subject = get_object_or_404(Subject, pk=pk)
    if request.method == 'POST':
        name = subject.name
        try:
            subject.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}": it is used by teachers '
                'or exams.')
            return redirect('subject_list')
        messages.success(request, f'Subject "{name}" deleted.')
        return redirect('subject_list')
    return render(request, 'school/subject_confirm_delete.html',
                  {'subject': subject})


# ---- Teachers ----------------------------------------------------

def teacher_list(request):
    query = request.GET.get('q', '').strip()
    subject_id = request.GET.get('subject', '')
    teachers = Teacher.objects.select_related('subject')
    if query:
        teachers = teachers.filter(
            Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(qualification__icontains=query)
            | Q(phone__icontains=query)
            | Q(email__icontains=query))
    if subject_id:
        teachers = teachers.filter(subject_id=subject_id)
    context = {
        'teachers': teachers,
        'query': query,
        'subjects': Subject.objects.all(),
        'selected_subject': subject_id,
    }
    return render(request, 'school/teacher_list.html', context)


def teacher_detail(request, pk):
    teacher = get_object_or_404(
        Teacher.objects.select_related('subject'), pk=pk)
    classes = teacher.classes.all()
    return render(request, 'school/teacher_detail.html',
                  {'teacher': teacher, 'classes': classes})


def teacher_create(request):
    form = TeacherForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        teacher = form.save()
        messages.success(request, f'Teacher {teacher} added.')
        return redirect(teacher)
    return render(request, 'school/teacher_form.html',
                  {'form': form, 'title': 'Add Teacher'})


def teacher_update(request, pk):
    teacher = get_object_or_404(Teacher, pk=pk)
    form = TeacherForm(request.POST or None, instance=teacher)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Teacher {teacher} updated.')
        return redirect(teacher)
    return render(request, 'school/teacher_form.html',
                  {'form': form,
                   'title': f'Edit Teacher {teacher}'})


def teacher_delete(request, pk):
    teacher = get_object_or_404(Teacher, pk=pk)
    if request.method == 'POST':
        name = str(teacher)
        teacher.delete()
        messages.success(request, f'Teacher {name} deleted.')
        return redirect('teacher_list')
    return render(request, 'school/teacher_confirm_delete.html',
                  {'teacher': teacher})


# ---- Students ----------------------------------------------------

def student_list(request):
    query = request.GET.get('q', '').strip()
    class_id = request.GET.get('class', '')
    students = Student.objects.select_related('school_class')
    if query:
        students = students.filter(
            Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(admission_number__icontains=query)
            | Q(guardian_name__icontains=query)
            | Q(guardian_phone__icontains=query))
    if class_id:
        students = students.filter(school_class_id=class_id)
    context = {
        'students': students,
        'query': query,
        'classes': SchoolClass.objects.all(),
        'selected_class': class_id,
    }
    return render(request, 'school/student_list.html', context)


def student_detail(request, pk):
    student = get_object_or_404(
        Student.objects.select_related('school_class'), pk=pk)
    attendance = student.attendance_records.order_by('-date')[:20]
    results = student.results.select_related(
        'exam', 'exam__subject').order_by('-exam__exam_date')
    fees = student.fees.all()
    return render(request, 'school/student_detail.html',
                  {'student': student, 'attendance': attendance,
                   'results': results, 'fees': fees})


def student_create(request):
    form = StudentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        student = form.save()
        messages.success(request, f'Student {student} added.')
        return redirect(student)
    return render(request, 'school/student_form.html',
                  {'form': form, 'title': 'Add Student'})


def student_update(request, pk):
    student = get_object_or_404(Student, pk=pk)
    form = StudentForm(request.POST or None, instance=student)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Student {student} updated.')
        return redirect(student)
    return render(request, 'school/student_form.html',
                  {'form': form,
                   'title': f'Edit Student {student}'})


def student_delete(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if request.method == 'POST':
        name = str(student)
        student.delete()
        messages.success(request, f'Student {name} deleted.')
        return redirect('student_list')
    return render(request, 'school/student_confirm_delete.html',
                  {'student': student})


# ---- Attendance --------------------------------------------------

def attendance_list(request):
    date = request.GET.get('date', '')
    status = request.GET.get('status', '')
    class_id = request.GET.get('class', '')
    records = Attendance.objects.select_related(
        'student', 'student__school_class')
    if date:
        records = records.filter(date=date)
    if status in dict(Attendance.STATUS_CHOICES):
        records = records.filter(status=status)
    if class_id:
        records = records.filter(student__school_class_id=class_id)
    context = {
        'records': records,
        'date_filter': date,
        'status_choices': Attendance.STATUS_CHOICES,
        'status_filter': status,
        'classes': SchoolClass.objects.all(),
        'selected_class': class_id,
        'today': timezone.localdate().isoformat(),
    }
    return render(request, 'school/attendance_list.html', context)


def attendance_create(request):
    form = AttendanceForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            record = form.save()
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            messages.success(
                request,
                f'Attendance marked: {record.student} — '
                f'{record.get_status_display()} on {record.date}.')
            return redirect('attendance_list')
    return render(request, 'school/attendance_form.html',
                  {'form': form, 'title': 'Mark Attendance'})


def attendance_update(request, pk):
    record = get_object_or_404(Attendance, pk=pk)
    form = AttendanceForm(request.POST or None, instance=record)
    if request.method == 'POST' and form.is_valid():
        try:
            form.save()
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            messages.success(request, 'Attendance updated.')
            return redirect('attendance_list')
    return render(request, 'school/attendance_form.html',
                  {'form': form,
                   'title': f'Edit Attendance — {record.student}'})


def attendance_delete(request, pk):
    record = get_object_or_404(Attendance, pk=pk)
    if request.method == 'POST':
        record.delete()
        messages.success(request, 'Attendance record deleted.')
        return redirect('attendance_list')
    return render(request, 'school/attendance_confirm_delete.html',
                  {'record': record})


# ---- Exams & results ----------------------------------------------

def exam_list(request):
    query = request.GET.get('q', '').strip()
    class_id = request.GET.get('class', '')
    exams = Exam.objects.select_related('subject', 'school_class')
    if query:
        exams = exams.filter(
            Q(name__icontains=query)
            | Q(subject__name__icontains=query))
    if class_id:
        exams = exams.filter(school_class_id=class_id)
    context = {
        'exams': exams,
        'query': query,
        'classes': SchoolClass.objects.all(),
        'selected_class': class_id,
    }
    return render(request, 'school/exam_list.html', context)


def exam_detail(request, pk):
    exam = get_object_or_404(
        Exam.objects.select_related('subject', 'school_class'),
        pk=pk)
    results = exam.results.select_related('student').order_by(
        'student__last_name')
    result_form = ResultForm(exam=exam)
    return render(request, 'school/exam_detail.html',
                  {'exam': exam, 'results': results,
                   'result_form': result_form})


def exam_create(request):
    form = ExamForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        exam = form.save()
        messages.success(request, f'Exam "{exam.name}" added.')
        return redirect(exam)
    return render(request, 'school/exam_form.html',
                  {'form': form, 'title': 'Add Exam'})


def exam_update(request, pk):
    exam = get_object_or_404(Exam, pk=pk)
    form = ExamForm(request.POST or None, instance=exam)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Exam "{exam.name}" updated.')
        return redirect(exam)
    return render(request, 'school/exam_form.html',
                  {'form': form,
                   'title': f'Edit Exam "{exam.name}"'})


def exam_delete(request, pk):
    exam = get_object_or_404(Exam, pk=pk)
    if request.method == 'POST':
        name = exam.name
        exam.delete()
        messages.success(request, f'Exam "{name}" deleted.')
        return redirect('exam_list')
    return render(request, 'school/exam_confirm_delete.html',
                  {'exam': exam})


def result_create(request, pk):
    exam = get_object_or_404(Exam, pk=pk)
    form = ResultForm(request.POST or None, exam=exam)
    if request.method == 'POST' and form.is_valid():
        result = form.save(commit=False)
        result.exam = exam
        try:
            result.save()
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            messages.success(
                request,
                f'Result added: {result.student} scored '
                f'{result.marks_obtained} — Grade {result.grade}.')
            return redirect(exam)
    return render(request, 'school/result_form.html',
                  {'form': form, 'exam': exam,
                   'title': f'Add Result to {exam.name}'})


def result_delete(request, exam_pk, pk):
    result = get_object_or_404(Result, pk=pk, exam_id=exam_pk)
    exam = result.exam
    if request.method == 'POST':
        result.delete()
        messages.success(
            request,
            f'Result for {result.student} deleted.')
        return redirect(exam)
    return render(request, 'school/result_confirm_delete.html',
                  {'result': result, 'exam': exam})


# ---- Fees ---------------------------------------------------------

def fee_list(request):
    status = request.GET.get('status', '')
    fee_type = request.GET.get('type', '')
    query = request.GET.get('q', '').strip()
    fees = Fee.objects.select_related('student')
    if query:
        fees = fees.filter(
            Q(student__first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(student__admission_number__icontains=query))
    if fee_type in dict(Fee.FEE_TYPE_CHOICES):
        fees = fees.filter(fee_type=fee_type)
    if status == 'paid':
        fees = fees.filter(amount_paid__gte=models.F('amount'))
    elif status == 'partial':
        fees = fees.filter(amount_paid__gt=0,
                           amount_paid__lt=models.F('amount'))
    elif status == 'due':
        fees = fees.filter(amount_paid=0)
    context = {
        'fees': fees,
        'query': query,
        'status_filter': status,
        'fee_type_choices': Fee.FEE_TYPE_CHOICES,
        'type_filter': fee_type,
        'total_charged': fees.aggregate(
            total=Sum('amount'))['total'] or Decimal('0.00'),
        'total_collected': fees.aggregate(
            total=Sum('amount_paid'))['total'] or Decimal('0.00'),
    }
    context['total_due'] = (context['total_charged']
                            - context['total_collected'])
    return render(request, 'school/fee_list.html', context)


def fee_create(request):
    form = FeeForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        fee = form.save()
        messages.success(
            request,
            f'Fee added for {fee.student}: '
            f'{fee.get_fee_type_display()} ৳{fee.amount}.')
        return redirect('fee_list')
    return render(request, 'school/fee_form.html',
                  {'form': form, 'title': 'Add Fee'})


def fee_update(request, pk):
    fee = get_object_or_404(Fee, pk=pk)
    form = FeeForm(request.POST or None, instance=fee)
    if request.method == 'POST' and form.is_valid():
        try:
            form.save()
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            messages.success(request, 'Fee updated.')
            return redirect('fee_list')
    return render(request, 'school/fee_form.html',
                  {'form': form,
                   'title': f'Edit Fee — {fee.student}'})


def fee_delete(request, pk):
    fee = get_object_or_404(Fee, pk=pk)
    if request.method == 'POST':
        fee.delete()
        messages.success(request, 'Fee deleted.')
        return redirect('fee_list')
    return render(request, 'school/fee_confirm_delete.html',
                  {'fee': fee})
