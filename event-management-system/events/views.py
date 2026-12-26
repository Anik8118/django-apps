"""Views for the Event Management System."""
from decimal import Decimal

from django.contrib import messages
from django.db.models import Q, Sum
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (CategoryForm, EventForm, OrganizerForm,
                    RegistrationForm)
from .models import Category, Event, Organizer, Registration


def dashboard(request):
    """Home page: totals, upcoming events and recent activity."""
    now = timezone.now()
    events = Event.objects.select_related('category', 'organizer')
    registrations = Registration.objects.select_related('event')
    confirmed = registrations.filter(status='confirmed')
    revenue = sum((r.total_price for r in confirmed),
                  Decimal('0.00'))
    context = {
        'total_events': events.count(),
        'upcoming_events': events.filter(
            status='upcoming', end_datetime__gte=now).count(),
        'ongoing_events': events.filter(status='ongoing').count(),
        'total_categories': Category.objects.count(),
        'total_organizers': Organizer.objects.count(),
        'total_registrations': confirmed.count(),
        'total_tickets_sold': confirmed.aggregate(
            total=Sum('number_of_tickets'))['total'] or 0,
        'total_revenue': revenue,
        'registrations_today': confirmed.filter(
            registered_at__date=timezone.localdate()).count(),
        'cancelled_registrations': registrations.filter(
            status='cancelled').count(),
        'upcoming_list': events.filter(
            status='upcoming', end_datetime__gte=now).order_by(
            'start_datetime')[:5],
        'recent_events': events.order_by('-created_at')[:5],
        'recent_registrations': registrations.order_by(
            '-registered_at')[:5],
        'today': timezone.localdate(),
    }
    return render(request, 'events/dashboard.html', context)


# ---- Categories --------------------------------------------------

def category_list(request):
    query = request.GET.get('q', '').strip()
    categories = Category.objects.all()
    if query:
        categories = categories.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query))
    return render(request, 'events/category_list.html',
                  {'categories': categories, 'query': query})


def category_detail(request, pk):
    category = get_object_or_404(Category, pk=pk)
    events = category.events.select_related('organizer').order_by(
        'start_datetime')
    return render(request, 'events/category_detail.html',
                  {'category': category, 'events': events})


def category_create(request):
    form = CategoryForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        category = form.save()
        messages.success(
            request, f'Category "{category}" added.')
        return redirect(category)
    return render(request, 'events/category_form.html',
                  {'form': form, 'title': 'Add Category'})


def category_update(request, pk):
    category = get_object_or_404(Category, pk=pk)
    form = CategoryForm(request.POST or None, instance=category)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request, f'Category "{category}" updated.')
        return redirect(category)
    return render(request, 'events/category_form.html',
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
                f'Cannot delete "{name}": it still has events.')
            return redirect('category_list')
        messages.success(request, f'Category "{name}" deleted.')
        return redirect('category_list')
    return render(request, 'events/category_confirm_delete.html',
                  {'category': category})


# ---- Organizers --------------------------------------------------

def organizer_list(request):
    query = request.GET.get('q', '').strip()
    organizers = Organizer.objects.all()
    if query:
        organizers = organizers.filter(
            Q(name__icontains=query)
            | Q(email__icontains=query)
            | Q(organization__icontains=query))
    return render(request, 'events/organizer_list.html',
                  {'organizers': organizers, 'query': query})


def organizer_detail(request, pk):
    organizer = get_object_or_404(Organizer, pk=pk)
    events = organizer.events.select_related('category').order_by(
        'start_datetime')
    return render(request, 'events/organizer_detail.html',
                  {'organizer': organizer, 'events': events})


def organizer_create(request):
    form = OrganizerForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        organizer = form.save()
        messages.success(
            request, f'Organizer "{organizer}" added.')
        return redirect(organizer)
    return render(request, 'events/organizer_form.html',
                  {'form': form, 'title': 'Add Organizer'})


def organizer_update(request, pk):
    organizer = get_object_or_404(Organizer, pk=pk)
    form = OrganizerForm(request.POST or None, instance=organizer)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request, f'Organizer "{organizer}" updated.')
        return redirect(organizer)
    return render(request, 'events/organizer_form.html',
                  {'form': form,
                   'title': f'Edit Organizer "{organizer}"'})


def organizer_delete(request, pk):
    organizer = get_object_or_404(Organizer, pk=pk)
    if request.method == 'POST':
        name = str(organizer)
        try:
            organizer.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}": it still has events.')
            return redirect('organizer_list')
        messages.success(request, f'Organizer "{name}" deleted.')
        return redirect('organizer_list')
    return render(request, 'events/organizer_confirm_delete.html',
                  {'organizer': organizer})


# ---- Events ------------------------------------------------------

def event_list(request):
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '')
    status = request.GET.get('status', '')
    organizer_id = request.GET.get('organizer', '')
    events = Event.objects.select_related('category', 'organizer')
    if query:
        events = events.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(venue__icontains=query))
    if category_id:
        events = events.filter(category_id=category_id)
    if status in dict(Event.STATUS_CHOICES):
        events = events.filter(status=status)
    if organizer_id:
        events = events.filter(organizer_id=organizer_id)
    context = {
        'events': events,
        'query': query,
        'categories': Category.objects.all(),
        'organizers': Organizer.objects.all(),
        'selected_category': category_id,
        'status_choices': Event.STATUS_CHOICES,
        'status_filter': status,
        'selected_organizer': organizer_id,
    }
    return render(request, 'events/event_list.html', context)


def event_detail(request, pk):
    event = get_object_or_404(
        Event.objects.select_related('category', 'organizer'), pk=pk)
    registrations = event.registrations.order_by('-registered_at')
    return render(request, 'events/event_detail.html',
                  {'event': event, 'registrations': registrations})


def event_create(request):
    form = EventForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        event = form.save()
        messages.success(request, f'Event "{event}" created.')
        return redirect(event)
    return render(request, 'events/event_form.html',
                  {'form': form, 'title': 'Add Event'})


def event_update(request, pk):
    event = get_object_or_404(Event, pk=pk)
    form = EventForm(request.POST or None, instance=event)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Event "{event}" updated.')
        return redirect(event)
    return render(request, 'events/event_form.html',
                  {'form': form, 'title': f'Edit Event "{event}"'})


def event_delete(request, pk):
    event = get_object_or_404(Event, pk=pk)
    if request.method == 'POST':
        name = str(event)
        event.delete()
        messages.success(request, f'Event "{name}" deleted.')
        return redirect('event_list')
    return render(request, 'events/event_confirm_delete.html',
                  {'event': event})


# ---- Registrations -----------------------------------------------

def registration_list(request):
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    event_id = request.GET.get('event', '')
    registrations = Registration.objects.select_related('event')
    if query:
        registrations = registrations.filter(
            Q(attendee_name__icontains=query)
            | Q(attendee_email__icontains=query)
            | Q(attendee_phone__icontains=query))
    if status in dict(Registration.STATUS_CHOICES):
        registrations = registrations.filter(status=status)
    if event_id:
        registrations = registrations.filter(event_id=event_id)
    context = {
        'registrations': registrations,
        'query': query,
        'status_choices': Registration.STATUS_CHOICES,
        'status_filter': status,
        'events': Event.objects.all(),
        'selected_event': event_id,
    }
    return render(request, 'events/registration_list.html', context)


def registration_detail(request, pk):
    registration = get_object_or_404(
        Registration.objects.select_related('event'), pk=pk)
    return render(request, 'events/registration_detail.html',
                  {'registration': registration})


def registration_create(request, event_pk=None):
    event = None
    if event_pk is not None:
        event = get_object_or_404(Event, pk=event_pk)
    form = RegistrationForm(request.POST or None, event=event)
    if request.method == 'POST' and form.is_valid():
        registration = form.save()
        messages.success(
            request,
            f'{registration.attendee_name} registered for '
            f'"{registration.event.title}".')
        return redirect(registration)
    title = (f'Register for "{event.title}"' if event
             else 'Add Registration')
    return render(request, 'events/registration_form.html',
                  {'form': form, 'title': title, 'event': event})


def registration_update(request, pk):
    registration = get_object_or_404(Registration, pk=pk)
    form = RegistrationForm(request.POST or None,
                            instance=registration)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request, f'Registration "{registration}" updated.')
        return redirect(registration)
    return render(request, 'events/registration_form.html',
                  {'form': form,
                   'title': f'Edit Registration "{registration}"',
                   'event': registration.event})


def registration_cancel(request, pk):
    """Cancel a registration — its seats are freed at once."""
    registration = get_object_or_404(Registration, pk=pk)
    if request.method == 'POST':
        registration.status = 'cancelled'
        registration.save()
        messages.success(
            request,
            f'Registration for {registration.attendee_name} '
            'cancelled — the seats are free again.')
        return redirect(registration.event)
    return render(request, 'events/registration_confirm_delete.html',
                  {'registration': registration, 'cancel': True})


def registration_delete(request, pk):
    registration = get_object_or_404(Registration, pk=pk)
    if request.method == 'POST':
        name = str(registration)
        event = registration.event
        registration.delete()
        messages.success(request, f'Registration "{name}" deleted.')
        return redirect(event)
    return render(request, 'events/registration_confirm_delete.html',
                  {'registration': registration, 'cancel': False})
