"""Views for the Online Course Management System."""
from decimal import Decimal

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render

from .forms import (CategoryForm, CourseForm, EnrollmentForm,
                    LessonForm, StudentForm)
from .models import (ACTIVE_STATUSES, REVENUE_STATUSES, Category,
                     Course, Enrollment, Lesson, Student)


def dashboard(request):
    """Home page: course, student and enrollment counts, revenue
    from active enrollments, and recent enrollments."""
    revenue = sum(
        (enrollment.course.price
         for enrollment in Enrollment.objects.filter(
             status__in=REVENUE_STATUSES).select_related('course')),
        Decimal('0.00'))
    context = {
        'total_courses': Course.objects.count(),
        'published_courses': Course.objects.filter(
            status='published').count(),
        'draft_courses': Course.objects.filter(
            status='draft').count(),
        'total_categories': Category.objects.count(),
        'total_students': Student.objects.count(),
        'total_enrollments': Enrollment.objects.count(),
        'active_enrollments': Enrollment.objects.filter(
            status__in=ACTIVE_STATUSES).count(),
        'completed_enrollments': Enrollment.objects.filter(
            status='completed').count(),
        'total_lessons': Lesson.objects.count(),
        'revenue': revenue,
        'courses_by_category': Category.objects.all(),
        'recent_enrollments': Enrollment.objects.select_related(
            'student', 'course').order_by('-created_at')[:10],
        'recent_courses': Course.objects.select_related(
            'category').order_by('-created_at')[:5],
    }
    return render(request, 'courses/dashboard.html', context)


# ---- Categories --------------------------------------------------

def category_list(request):
    """All categories with their course counts."""
    query = request.GET.get('q', '').strip()
    categories = Category.objects.all()
    if query:
        categories = categories.filter(name__icontains=query)
    return render(request, 'courses/category_list.html',
                  {'categories': categories, 'query': query})


def category_create(request):
    form = CategoryForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        category = form.save()
        messages.success(request, f'Category "{category.name}" added.')
        return redirect('category_list')
    return render(request, 'courses/category_form.html',
                  {'form': form, 'title': 'Add Category'})


def category_update(request, pk):
    category = get_object_or_404(Category, pk=pk)
    form = CategoryForm(request.POST or None, instance=category)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Category "{category.name}" updated.')
        return redirect('category_list')
    return render(request, 'courses/category_form.html',
                  {'form': form,
                   'title': f'Edit Category "{category.name}"'})


def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        name = category.name
        try:
            category.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}": it still has courses.')
            return redirect('category_list')
        messages.success(request, f'Category "{name}" deleted.')
        return redirect('category_list')
    return render(request, 'courses/category_confirm_delete.html',
                  {'category': category})


# ---- Courses -----------------------------------------------------

def course_list(request):
    """All courses: search by title or instructor, filter by
    category or status."""
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '')
    status = request.GET.get('status', '')
    courses = Course.objects.select_related('category')
    if query:
        courses = courses.filter(
            Q(title__icontains=query)
            | Q(instructor__icontains=query))
    if category_id:
        courses = courses.filter(category_id=category_id)
    if status in dict(Course.STATUS_CHOICES):
        courses = courses.filter(status=status)
    context = {
        'courses': courses,
        'query': query,
        'categories': Category.objects.all(),
        'selected_category': category_id,
        'status_choices': Course.STATUS_CHOICES,
        'selected_status': status,
    }
    return render(request, 'courses/course_list.html', context)


def course_detail(request, pk):
    course = get_object_or_404(
        Course.objects.select_related('category'), pk=pk)
    lessons = course.lessons.all()
    enrollments = course.enrollments.select_related(
        'student').order_by('-enrolled_date')
    return render(request, 'courses/course_detail.html',
                  {'course': course, 'lessons': lessons,
                   'enrollments': enrollments})


def course_create(request):
    form = CourseForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        course = form.save()
        messages.success(request, f'Course "{course.title}" added.')
        return redirect(course)
    return render(request, 'courses/course_form.html',
                  {'form': form, 'title': 'Add Course'})


def course_update(request, pk):
    course = get_object_or_404(Course, pk=pk)
    form = CourseForm(request.POST or None, instance=course)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Course "{course.title}" updated.')
        return redirect(course)
    return render(request, 'courses/course_form.html',
                  {'form': form,
                   'title': f'Edit Course "{course.title}"'})


def course_delete(request, pk):
    course = get_object_or_404(Course, pk=pk)
    if request.method == 'POST':
        title = course.title
        try:
            course.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{title}": it has enrollments on '
                'record.')
            return redirect('course_list')
        messages.success(request, f'Course "{title}" deleted.')
        return redirect('course_list')
    return render(request, 'courses/course_confirm_delete.html',
                  {'course': course})


# ---- Students ----------------------------------------------------

def student_list(request):
    """All students: search by name, email or phone."""
    query = request.GET.get('q', '').strip()
    students = Student.objects.all()
    if query:
        students = students.filter(
            Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(email__icontains=query)
            | Q(phone__icontains=query))
    return render(request, 'courses/student_list.html',
                  {'students': students, 'query': query})


def student_detail(request, pk):
    student = get_object_or_404(Student, pk=pk)
    enrollments = student.enrollments.select_related(
        'course').order_by('-enrolled_date')
    return render(request, 'courses/student_detail.html',
                  {'student': student, 'enrollments': enrollments})


def student_create(request):
    form = StudentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        student = form.save()
        messages.success(request, f'Student {student} registered.')
        return redirect(student)
    return render(request, 'courses/student_form.html',
                  {'form': form, 'title': 'Register Student'})


def student_update(request, pk):
    student = get_object_or_404(Student, pk=pk)
    form = StudentForm(request.POST or None, instance=student)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Student {student} updated.')
        return redirect(student)
    return render(request, 'courses/student_form.html',
                  {'form': form, 'title': f'Edit {student}'})


def student_delete(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if request.method == 'POST':
        name = str(student)
        try:
            student.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete {name}: they have enrollments on '
                'record.')
            return redirect('student_list')
        messages.success(request, f'Student {name} deleted.')
        return redirect('student_list')
    return render(request, 'courses/student_confirm_delete.html',
                  {'student': student})


# ---- Enrollments -------------------------------------------------

def enrollment_list(request):
    """All enrollments: filter by status, student or course."""
    status = request.GET.get('status', '')
    student_id = request.GET.get('student', '')
    course_id = request.GET.get('course', '')
    enrollments = Enrollment.objects.select_related('student', 'course')
    if status in dict(Enrollment.STATUS_CHOICES):
        enrollments = enrollments.filter(status=status)
    if student_id:
        enrollments = enrollments.filter(student_id=student_id)
    if course_id:
        enrollments = enrollments.filter(course_id=course_id)
    context = {
        'enrollments': enrollments,
        'status_choices': Enrollment.STATUS_CHOICES,
        'status_filter': status,
        'students': Student.objects.all(),
        'selected_student': student_id,
        'courses': Course.objects.all(),
        'selected_course': course_id,
    }
    return render(request, 'courses/enrollment_list.html', context)


def enrollment_detail(request, pk):
    enrollment = get_object_or_404(
        Enrollment.objects.select_related('student', 'course'), pk=pk)
    return render(request, 'courses/enrollment_detail.html',
                  {'enrollment': enrollment})


def enrollment_create(request):
    form = EnrollmentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        enrollment = form.save()
        messages.success(
            request,
            f'{enrollment.student} enrolled in '
            f'"{enrollment.course.title}".')
        return redirect(enrollment)
    return render(request, 'courses/enrollment_form.html',
                  {'form': form, 'title': 'New Enrollment'})


def enrollment_update(request, pk):
    enrollment = get_object_or_404(Enrollment, pk=pk)
    form = EnrollmentForm(request.POST or None, instance=enrollment)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request, f'Enrollment #{enrollment.pk} updated.')
        return redirect(enrollment)
    return render(request, 'courses/enrollment_form.html',
                  {'form': form,
                   'title': f'Edit Enrollment #{enrollment.pk}'})


def enrollment_delete(request, pk):
    enrollment = get_object_or_404(Enrollment, pk=pk)
    if request.method == 'POST':
        enrollment.delete()
        messages.success(request, f'Enrollment #{pk} deleted.')
        return redirect('enrollment_list')
    return render(request, 'courses/enrollment_confirm_delete.html',
                  {'enrollment': enrollment})


def enrollment_complete(request, pk):
    enrollment = get_object_or_404(Enrollment, pk=pk)
    if request.method == 'POST':
        try:
            enrollment.complete()
        except ValidationError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(
                request,
                f'{enrollment.student} completed '
                f'"{enrollment.course.title}" — 100% progress.')
    return redirect(enrollment)


def enrollment_drop(request, pk):
    enrollment = get_object_or_404(Enrollment, pk=pk)
    if request.method == 'POST':
        try:
            enrollment.drop()
        except ValidationError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(
                request,
                f'{enrollment.student} dropped '
                f'"{enrollment.course.title}".')
    return redirect(enrollment)


# ---- Lessons -----------------------------------------------------

def lesson_create(request, course_pk):
    course = get_object_or_404(Course, pk=course_pk)
    form = LessonForm(request.POST or None,
                      initial={'course': course})
    if request.method == 'POST' and form.is_valid():
        lesson = form.save()
        messages.success(
            request,
            f'Lesson {lesson.order}: "{lesson.title}" added to '
            f'"{course.title}".')
        return redirect(course)
    return render(request, 'courses/lesson_form.html',
                  {'form': form, 'course': course,
                   'title': f'Add Lesson to "{course.title}"'})


def lesson_update(request, pk):
    lesson = get_object_or_404(
        Lesson.objects.select_related('course'), pk=pk)
    form = LessonForm(request.POST or None, instance=lesson)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Lesson "{lesson.title}" updated.')
        return redirect(lesson.course)
    return render(request, 'courses/lesson_form.html',
                  {'form': form, 'course': lesson.course,
                   'title': f'Edit Lesson "{lesson.title}"'})


def lesson_delete(request, pk):
    lesson = get_object_or_404(
        Lesson.objects.select_related('course'), pk=pk)
    course = lesson.course
    if request.method == 'POST':
        title = lesson.title
        lesson.delete()
        messages.success(request, f'Lesson "{title}" deleted.')
        return redirect(course)
    return render(request, 'courses/lesson_confirm_delete.html',
                  {'lesson': lesson, 'course': course})
