"""Views for the Customer Relationship Management System."""
from decimal import Decimal

from django.contrib import messages
from django.db.models import Q, Sum
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (ContactForm, CustomerForm, DealForm,
                    InteractionForm)
from .models import Contact, Customer, Deal, Interaction


def dashboard(request):
    """Home page: totals, pipeline value, follow-ups and
    recent activity."""
    today = timezone.localdate()
    customers = Customer.objects.all()
    deals = Deal.objects.select_related('customer')
    interactions = Interaction.objects.select_related(
        'customer', 'deal')
    open_deals = deals.filter(stage__in=Deal.OPEN_STAGES)
    pipeline_value = (open_deals.aggregate(
        total=Sum('value'))['total'] or Decimal('0.00'))
    won_value = (deals.filter(stage='won').aggregate(
        total=Sum('value'))['total'] or Decimal('0.00'))
    context = {
        'total_customers': customers.count(),
        'total_leads': customers.filter(status='lead').count(),
        'total_prospects': customers.filter(
            status='prospect').count(),
        'total_active_customers': customers.filter(
            status='customer').count(),
        'total_contacts': Contact.objects.count(),
        'total_deals': deals.count(),
        'open_deals': open_deals.count(),
        'won_deals': deals.filter(stage='won').count(),
        'lost_deals': deals.filter(stage='lost').count(),
        'pipeline_value': pipeline_value,
        'won_value': won_value,
        'total_interactions': interactions.count(),
        'interactions_today': interactions.filter(
            interaction_date__date=today).count(),
        'overdue_follow_ups': interactions.filter(
            follow_up_date__lt=today).count(),
        'follow_ups_today': interactions.filter(
            follow_up_date=today).count(),
        'deals_by_stage': [
            (label, deals.filter(stage=value).count())
            for value, label in Deal.STAGE_CHOICES],
        'overdue_list': interactions.filter(
            follow_up_date__lt=today).order_by(
            'follow_up_date')[:5],
        'recent_deals': deals.order_by('-created_at')[:5],
        'recent_customers': customers.order_by('-created_at')[:5],
        'recent_interactions': interactions.order_by(
            '-interaction_date')[:5],
        'today': today,
    }
    return render(request, 'crm/dashboard.html', context)


# ---- Customers ---------------------------------------------------

def customer_list(request):
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    source = request.GET.get('source', '')
    customers = Customer.objects.all()
    if query:
        customers = customers.filter(
            Q(name__icontains=query)
            | Q(company__icontains=query)
            | Q(email__icontains=query)
            | Q(phone__icontains=query))
    if status in dict(Customer.STATUS_CHOICES):
        customers = customers.filter(status=status)
    if source in dict(Customer.SOURCE_CHOICES):
        customers = customers.filter(source=source)
    context = {
        'customers': customers,
        'query': query,
        'status_choices': Customer.STATUS_CHOICES,
        'status_filter': status,
        'source_choices': Customer.SOURCE_CHOICES,
        'source_filter': source,
    }
    return render(request, 'crm/customer_list.html', context)


def customer_detail(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    context = {
        'customer': customer,
        'contacts': customer.contacts.all(),
        'deals': customer.deals.select_related('customer'),
        'interactions': customer.interactions.select_related(
            'deal').order_by('-interaction_date'),
    }
    return render(request, 'crm/customer_detail.html', context)


def customer_create(request):
    form = CustomerForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        customer = form.save()
        messages.success(
            request, f'Customer "{customer}" added.')
        return redirect(customer)
    return render(request, 'crm/customer_form.html',
                  {'form': form, 'title': 'Add Customer'})


def customer_update(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    form = CustomerForm(request.POST or None, instance=customer)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request, f'Customer "{customer}" updated.')
        return redirect(customer)
    return render(request, 'crm/customer_form.html',
                  {'form': form,
                   'title': f'Edit Customer "{customer}"'})


def customer_delete(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == 'POST':
        name = str(customer)
        try:
            customer.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}": it still has deals.')
            return redirect('customer_list')
        messages.success(request, f'Customer "{name}" deleted.')
        return redirect('customer_list')
    return render(request, 'crm/customer_confirm_delete.html',
                  {'customer': customer})


# ---- Contacts ----------------------------------------------------

def contact_list(request):
    query = request.GET.get('q', '').strip()
    customer_id = request.GET.get('customer', '')
    contacts = Contact.objects.select_related('customer')
    if query:
        contacts = contacts.filter(
            Q(name__icontains=query)
            | Q(email__icontains=query)
            | Q(role__icontains=query))
    if customer_id:
        contacts = contacts.filter(customer_id=customer_id)
    context = {
        'contacts': contacts,
        'query': query,
        'customers': Customer.objects.all(),
        'selected_customer': customer_id,
    }
    return render(request, 'crm/contact_list.html', context)


def contact_detail(request, pk):
    contact = get_object_or_404(
        Contact.objects.select_related('customer'), pk=pk)
    return render(request, 'crm/contact_detail.html',
                  {'contact': contact})


def contact_create(request, customer_pk=None):
    customer = None
    if customer_pk is not None:
        customer = get_object_or_404(Customer, pk=customer_pk)
    form = ContactForm(request.POST or None, customer=customer)
    if request.method == 'POST' and form.is_valid():
        contact = form.save()
        messages.success(
            request, f'Contact "{contact.name}" added.')
        return redirect(contact)
    title = (f'Add Contact for "{customer.name}"' if customer
             else 'Add Contact')
    return render(request, 'crm/contact_form.html',
                  {'form': form, 'title': title,
                   'customer': customer})


def contact_update(request, pk):
    contact = get_object_or_404(Contact, pk=pk)
    form = ContactForm(request.POST or None, instance=contact)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request, f'Contact "{contact.name}" updated.')
        return redirect(contact)
    return render(request, 'crm/contact_form.html',
                  {'form': form,
                   'title': f'Edit Contact "{contact.name}"',
                   'customer': contact.customer})


def contact_delete(request, pk):
    contact = get_object_or_404(Contact, pk=pk)
    if request.method == 'POST':
        name = str(contact)
        customer = contact.customer
        contact.delete()
        messages.success(request, f'Contact "{name}" deleted.')
        return redirect(customer)
    return render(request, 'crm/contact_confirm_delete.html',
                  {'contact': contact})


# ---- Deals -------------------------------------------------------

def deal_list(request):
    query = request.GET.get('q', '').strip()
    stage = request.GET.get('stage', '')
    customer_id = request.GET.get('customer', '')
    deals = Deal.objects.select_related('customer')
    if query:
        deals = deals.filter(
            Q(title__icontains=query)
            | Q(customer__name__icontains=query)
            | Q(customer__company__icontains=query))
    if stage in dict(Deal.STAGE_CHOICES):
        deals = deals.filter(stage=stage)
    if customer_id:
        deals = deals.filter(customer_id=customer_id)
    context = {
        'deals': deals,
        'query': query,
        'stage_choices': Deal.STAGE_CHOICES,
        'stage_filter': stage,
        'customers': Customer.objects.all(),
        'selected_customer': customer_id,
    }
    return render(request, 'crm/deal_list.html', context)


def deal_detail(request, pk):
    deal = get_object_or_404(
        Deal.objects.select_related('customer'), pk=pk)
    interactions = deal.interactions.select_related(
        'customer').order_by('-interaction_date')
    return render(request, 'crm/deal_detail.html',
                  {'deal': deal, 'interactions': interactions})


def deal_create(request, customer_pk=None):
    customer = None
    if customer_pk is not None:
        customer = get_object_or_404(Customer, pk=customer_pk)
    form = DealForm(request.POST or None, customer=customer)
    if request.method == 'POST' and form.is_valid():
        deal = form.save()
        messages.success(request, f'Deal "{deal.title}" created.')
        return redirect(deal)
    title = (f'Add Deal for "{customer.name}"' if customer
             else 'Add Deal')
    return render(request, 'crm/deal_form.html',
                  {'form': form, 'title': title,
                   'customer': customer})


def deal_update(request, pk):
    deal = get_object_or_404(Deal, pk=pk)
    form = DealForm(request.POST or None, instance=deal)
    if request.method == 'POST' and form.is_valid():
        try:
            form.save()
        except Exception as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(
                request, f'Deal "{deal.title}" updated.')
            return redirect(deal)
    return render(request, 'crm/deal_form.html',
                  {'form': form,
                   'title': f'Edit Deal "{deal.title}"',
                   'customer': deal.customer})


def deal_delete(request, pk):
    deal = get_object_or_404(Deal, pk=pk)
    if request.method == 'POST':
        if deal.is_closed:
            messages.error(
                request,
                f'Cannot delete "{deal.title}": it is a closed '
                f'({deal.get_stage_display().lower()}) deal.')
            return redirect(deal)
        name = str(deal)
        customer = deal.customer
        deal.delete()
        messages.success(request, f'Deal "{name}" deleted.')
        return redirect(customer)
    return render(request, 'crm/deal_confirm_delete.html',
                  {'deal': deal})


def deal_close(request, pk, result):
    """Close an open deal as won or lost, in one click."""
    deal = get_object_or_404(Deal, pk=pk)
    if result not in ('won', 'lost'):
        messages.error(request, 'Unknown close result.')
        return redirect(deal)
    if request.method == 'POST':
        if deal.is_closed:
            messages.error(
                request,
                f'This deal is already '
                f'{deal.get_stage_display().lower()}.')
            return redirect(deal)
        deal.stage = result
        deal.save()
        messages.success(
            request,
            f'Deal "{deal.title}" marked as '
            f'{deal.get_stage_display().lower()}.')
        return redirect(deal)
    return render(request, 'crm/deal_confirm_close.html',
                  {'deal': deal, 'result': result})


# ---- Interactions ------------------------------------------------

def interaction_list(request):
    query = request.GET.get('q', '').strip()
    interaction_type = request.GET.get('type', '')
    customer_id = request.GET.get('customer', '')
    interactions = Interaction.objects.select_related(
        'customer', 'deal')
    if query:
        interactions = interactions.filter(
            Q(subject__icontains=query)
            | Q(notes__icontains=query)
            | Q(customer__name__icontains=query))
    if interaction_type in dict(Interaction.TYPE_CHOICES):
        interactions = interactions.filter(
            interaction_type=interaction_type)
    if customer_id:
        interactions = interactions.filter(customer_id=customer_id)
    context = {
        'interactions': interactions,
        'query': query,
        'type_choices': Interaction.TYPE_CHOICES,
        'type_filter': interaction_type,
        'customers': Customer.objects.all(),
        'selected_customer': customer_id,
    }
    return render(request, 'crm/interaction_list.html', context)


def follow_up_list(request):
    """Follow-ups due: overdue first, then today, then future."""
    today = timezone.localdate()
    interactions = Interaction.objects.select_related(
        'customer', 'deal').exclude(follow_up_date__isnull=True)
    context = {
        'overdue': interactions.filter(
            follow_up_date__lt=today).order_by('follow_up_date'),
        'due_today': interactions.filter(
            follow_up_date=today).order_by('follow_up_date'),
        'upcoming': interactions.filter(
            follow_up_date__gt=today).order_by('follow_up_date'),
        'today': today,
    }
    return render(request, 'crm/follow_up_list.html', context)


def interaction_detail(request, pk):
    interaction = get_object_or_404(
        Interaction.objects.select_related('customer', 'deal'),
        pk=pk)
    return render(request, 'crm/interaction_detail.html',
                  {'interaction': interaction})


def interaction_create(request, customer_pk=None):
    customer = None
    if customer_pk is not None:
        customer = get_object_or_404(Customer, pk=customer_pk)
    form = InteractionForm(request.POST or None, customer=customer)
    if request.method == 'POST' and form.is_valid():
        interaction = form.save()
        messages.success(
            request,
            f'Interaction "{interaction.subject}" logged.')
        return redirect(interaction)
    title = (f'Log Interaction for "{customer.name}"' if customer
             else 'Log Interaction')
    return render(request, 'crm/interaction_form.html',
                  {'form': form, 'title': title,
                   'customer': customer})


def interaction_update(request, pk):
    interaction = get_object_or_404(Interaction, pk=pk)
    form = InteractionForm(request.POST or None,
                           instance=interaction)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request,
            f'Interaction "{interaction.subject}" updated.')
        return redirect(interaction)
    return render(request, 'crm/interaction_form.html',
                  {'form': form,
                   'title': f'Edit Interaction '
                            f'"{interaction.subject}"',
                   'customer': interaction.customer})


def interaction_delete(request, pk):
    interaction = get_object_or_404(Interaction, pk=pk)
    if request.method == 'POST':
        name = str(interaction)
        customer = interaction.customer
        interaction.delete()
        messages.success(
            request, f'Interaction "{name}" deleted.')
        return redirect(customer)
    return render(request, 'crm/interaction_confirm_delete.html',
                  {'interaction': interaction})
