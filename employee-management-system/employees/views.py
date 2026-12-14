"""Views for the Employee Management System."""
from django.contrib import messages
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render

from .forms import DepartmentForm, EmployeeForm
from .models import Department, Employee


def dashboard(request):
    """Home page: totals, per-department counts, recent joiners."""
    employees = Employee.objects.select_related('department')
    context = {
        'total_employees': employees.count(),
        'active_employees': employees.filter(status='active').count(),
        'on_leave_employees': employees.filter(status='on_leave').count(),
        'resigned_employees': employees.filter(status='resigned').count(),
        'department_counts': Department.objects.annotate(
            dept_employee_count=Count('employees')).order_by('-dept_employee_count'),
        'recent_joiners': employees.order_by('-joining_date', '-created_at')[:10],
    }
    return render(request, 'employees/dashboard.html', context)


def employee_list(request):
    """All employees: search by name/employee ID/email, filter by
    department or status."""
    query = request.GET.get('q', '').strip()
    department_id = request.GET.get('department', '')
    status = request.GET.get('status', '')
    employees = Employee.objects.select_related('department')
    if query:
        employees = employees.filter(
            Q(name__icontains=query) | Q(employee_id__icontains=query)
            | Q(email__icontains=query))
    if department_id:
        employees = employees.filter(department_id=department_id)
    if status in dict(Employee.STATUS_CHOICES):
        employees = employees.filter(status=status)
    context = {
        'employees': employees,
        'query': query,
        'departments': Department.objects.all(),
        'selected_department': department_id,
        'status_choices': Employee.STATUS_CHOICES,
        'status_filter': status,
    }
    return render(request, 'employees/employee_list.html', context)


def employee_detail(request, pk):
    employee = get_object_or_404(Employee, pk=pk)
    return render(request, 'employees/employee_detail.html',
                  {'employee': employee})


def employee_create(request):
    form = EmployeeForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        employee = form.save()
        messages.success(
            request,
            f'Employee "{employee.name}" ({employee.employee_id}) added.')
        return redirect(employee)
    return render(request, 'employees/employee_form.html',
                  {'form': form, 'title': 'Add Employee'})


def employee_update(request, pk):
    employee = get_object_or_404(Employee, pk=pk)
    form = EmployeeForm(request.POST or None, instance=employee)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'"{employee.name}" updated.')
        return redirect(employee)
    return render(request, 'employees/employee_form.html',
                  {'form': form, 'title': f'Edit {employee.name}'})


def employee_delete(request, pk):
    employee = get_object_or_404(Employee, pk=pk)
    if request.method == 'POST':
        name = employee.name
        employee.delete()
        messages.success(request, f'"{name}" deleted.')
        return redirect('employee_list')
    return render(request, 'employees/employee_confirm_delete.html',
                  {'employee': employee})


def department_list(request):
    departments = Department.objects.annotate(
        dept_employee_count=Count('employees'))
    return render(request, 'employees/department_list.html',
                  {'departments': departments})


def department_create(request):
    form = DepartmentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        department = form.save()
        messages.success(
            request, f'Department "{department.name}" added.')
        return redirect('department_list')
    return render(request, 'employees/department_form.html',
                  {'form': form, 'title': 'Add Department'})


def department_update(request, pk):
    department = get_object_or_404(Department, pk=pk)
    form = DepartmentForm(request.POST or None, instance=department)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Department "{department.name}" updated.')
        return redirect('department_list')
    return render(request, 'employees/department_form.html',
                  {'form': form, 'title': f'Edit {department.name}'})


def department_delete(request, pk):
    department = get_object_or_404(Department, pk=pk)
    if request.method == 'POST':
        name = department.name
        try:
            department.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}": it still has employees. '
                'Move or delete those employees first.')
            return redirect('department_list')
        messages.success(request, f'Department "{name}" deleted.')
        return redirect('department_list')
    return render(request, 'employees/department_confirm_delete.html',
                  {'department': department})
