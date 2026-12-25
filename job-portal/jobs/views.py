"""Views for the Job Portal."""
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (ApplicationForm, CategoryForm, CompanyForm,
                    JobForm)
from .models import Application, Category, Company, Job


def dashboard(request):
    """Home page: totals, open jobs and recent postings."""
    today = timezone.localdate()
    jobs = Job.objects.select_related('company', 'category')
    applications = Application.objects.select_related(
        'job', 'job__company')
    context = {
        'total_jobs': jobs.count(),
        'active_jobs': jobs.filter(is_active=True).count(),
        'open_jobs': jobs.filter(
            is_active=True,
            application_deadline__gte=today).count(),
        'total_categories': Category.objects.count(),
        'total_companies': Company.objects.count(),
        'total_applications': applications.count(),
        'applications_today': applications.filter(
            applied_at__date=today).count(),
        'pending_applications': applications.filter(
            status='pending').count(),
        'shortlisted_applications': applications.filter(
            status='shortlisted').count(),
        'recent_jobs': jobs.order_by('-posted_date')[:5],
        'recent_applications': applications.order_by(
            '-applied_at')[:5],
        'closing_soon': jobs.filter(
            is_active=True,
            application_deadline__gte=today,
            application_deadline__lte=today +
            timezone.timedelta(days=7)).order_by(
            'application_deadline')[:5],
        'today': today,
    }
    return render(request, 'jobs/dashboard.html', context)


# ---- Categories --------------------------------------------------

def category_list(request):
    query = request.GET.get('q', '').strip()
    categories = Category.objects.all()
    if query:
        categories = categories.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query))
    return render(request, 'jobs/category_list.html',
                  {'categories': categories, 'query': query})


def category_detail(request, pk):
    category = get_object_or_404(Category, pk=pk)
    jobs = category.jobs.select_related('company').order_by(
        '-posted_date')
    return render(request, 'jobs/category_detail.html',
                  {'category': category, 'jobs': jobs})


def category_create(request):
    form = CategoryForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        category = form.save()
        messages.success(
            request, f'Category "{category}" added.')
        return redirect(category)
    return render(request, 'jobs/category_form.html',
                  {'form': form, 'title': 'Add Category'})


def category_update(request, pk):
    category = get_object_or_404(Category, pk=pk)
    form = CategoryForm(request.POST or None, instance=category)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request, f'Category "{category}" updated.')
        return redirect(category)
    return render(request, 'jobs/category_form.html',
                  {'form': form,
                   'title': f'Edit Category "{category}"'})


def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        name = str(category)
        try:
            category.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}": it still has jobs.')
            return redirect('category_list')
        messages.success(request, f'Category "{name}" deleted.')
        return redirect('category_list')
    return render(request, 'jobs/category_confirm_delete.html',
                  {'category': category})


# ---- Companies ---------------------------------------------------

def company_list(request):
    query = request.GET.get('q', '').strip()
    companies = Company.objects.all()
    if query:
        companies = companies.filter(
            Q(name__icontains=query)
            | Q(location__icontains=query))
    return render(request, 'jobs/company_list.html',
                  {'companies': companies, 'query': query})


def company_detail(request, pk):
    company = get_object_or_404(Company, pk=pk)
    jobs = company.jobs.select_related('category').order_by(
        '-posted_date')
    return render(request, 'jobs/company_detail.html',
                  {'company': company, 'jobs': jobs})


def company_create(request):
    form = CompanyForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        company = form.save()
        messages.success(
            request, f'Company "{company}" added.')
        return redirect(company)
    return render(request, 'jobs/company_form.html',
                  {'form': form, 'title': 'Add Company'})


def company_update(request, pk):
    company = get_object_or_404(Company, pk=pk)
    form = CompanyForm(request.POST or None, instance=company)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request, f'Company "{company}" updated.')
        return redirect(company)
    return render(request, 'jobs/company_form.html',
                  {'form': form,
                   'title': f'Edit Company "{company}"'})


def company_delete(request, pk):
    company = get_object_or_404(Company, pk=pk)
    if request.method == 'POST':
        name = str(company)
        try:
            company.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}": it still has jobs.')
            return redirect('company_list')
        messages.success(request, f'Company "{name}" deleted.')
        return redirect('company_list')
    return render(request, 'jobs/company_confirm_delete.html',
                  {'company': company})


# ---- Jobs --------------------------------------------------------

def job_list(request):
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '')
    location = request.GET.get('location', '').strip()
    job_type = request.GET.get('type', '')
    jobs = Job.objects.select_related('company', 'category')
    if query:
        jobs = jobs.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(company__name__icontains=query))
    if category_id:
        jobs = jobs.filter(category_id=category_id)
    if location:
        jobs = jobs.filter(location__icontains=location)
    if job_type in dict(Job.JOB_TYPE_CHOICES):
        jobs = jobs.filter(job_type=job_type)
    context = {
        'jobs': jobs,
        'query': query,
        'categories': Category.objects.all(),
        'selected_category': category_id,
        'location': location,
        'job_type_choices': Job.JOB_TYPE_CHOICES,
        'type_filter': job_type,
    }
    return render(request, 'jobs/job_list.html', context)


def job_detail(request, pk):
    job = get_object_or_404(
        Job.objects.select_related('company', 'category'), pk=pk)
    applications = job.applications.order_by('-applied_at')
    return render(request, 'jobs/job_detail.html',
                  {'job': job, 'applications': applications})


def job_create(request):
    form = JobForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        job = form.save()
        messages.success(request, f'Job "{job}" posted.')
        return redirect(job)
    return render(request, 'jobs/job_form.html',
                  {'form': form, 'title': 'Post a Job'})


def job_update(request, pk):
    job = get_object_or_404(Job, pk=pk)
    form = JobForm(request.POST or None, instance=job)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Job "{job}" updated.')
        return redirect(job)
    return render(request, 'jobs/job_form.html',
                  {'form': form, 'title': f'Edit Job "{job}"'})


def job_delete(request, pk):
    job = get_object_or_404(Job, pk=pk)
    if request.method == 'POST':
        name = str(job)
        job.delete()
        messages.success(request, f'Job "{name}" deleted.')
        return redirect('job_list')
    return render(request, 'jobs/job_confirm_delete.html',
                  {'job': job})


# ---- Applications ------------------------------------------------

def application_list(request):
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    job_id = request.GET.get('job', '')
    applications = Application.objects.select_related(
        'job', 'job__company')
    if query:
        applications = applications.filter(
            Q(applicant_name__icontains=query)
            | Q(applicant_email__icontains=query)
            | Q(applicant_phone__icontains=query))
    if status in dict(Application.STATUS_CHOICES):
        applications = applications.filter(status=status)
    if job_id:
        applications = applications.filter(job_id=job_id)
    context = {
        'applications': applications,
        'query': query,
        'status_choices': Application.STATUS_CHOICES,
        'status_filter': status,
        'jobs': Job.objects.select_related('company'),
        'selected_job': job_id,
    }
    return render(request, 'jobs/application_list.html', context)


def application_detail(request, pk):
    application = get_object_or_404(
        Application.objects.select_related(
            'job', 'job__company', 'job__category'), pk=pk)
    return render(request, 'jobs/application_detail.html',
                  {'application': application})


def application_create(request):
    job = None
    job_id = request.GET.get('job', '')
    if job_id:
        job = get_object_or_404(Job, pk=job_id)
    form = ApplicationForm(request.POST or None, job=job)
    if request.method == 'POST' and form.is_valid():
        try:
            application = form.save()
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            messages.success(
                request,
                f'Application submitted: '
                f'{application.applicant_name} for '
                f'"{application.job.title}".')
            return redirect(application)
    return render(request, 'jobs/application_form.html',
                  {'form': form, 'title': 'Apply for a Job',
                   'job': job})


def application_update(request, pk):
    application = get_object_or_404(Application, pk=pk)
    form = ApplicationForm(
        request.POST or None, instance=application)
    if request.method == 'POST' and form.is_valid():
        try:
            form.save()
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            messages.success(request, 'Application updated.')
            return redirect(application)
    return render(request, 'jobs/application_form.html',
                  {'form': form,
                   'title': f'Edit Application — '
                            f'{application.applicant_name}',
                   'job': application.job})


def application_delete(request, pk):
    application = get_object_or_404(Application, pk=pk)
    if request.method == 'POST':
        name = str(application)
        application.delete()
        messages.success(
            request, f'Application "{name}" deleted.')
        return redirect('application_list')
    return render(request, 'jobs/application_confirm_delete.html',
                  {'application': application})
