"""Views for the Real Estate Management System."""
from django.contrib import messages
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (AgentForm, ClientForm, DealForm, InquiryForm,
                    PropertyForm, SiteVisitForm)
from .models import (Agent, Client, Deal, Inquiry, Property,
                     SiteVisit)


def dashboard(request):
    """Home page: totals, upcoming visits and recent activity."""
    now = timezone.now()
    today = timezone.localdate()
    properties = Property.objects.select_related('agent')
    agents = Agent.objects.all()
    clients = Client.objects.all()
    visits = SiteVisit.objects.select_related(
        'property', 'client', 'agent')
    deals = Deal.objects.select_related(
        'property', 'client', 'agent')
    inquiries = Inquiry.objects.select_related(
        'property', 'client')
    context = {
        'total_properties': properties.count(),
        'available_properties': properties.filter(
            status='available').count(),
        'booked_properties': properties.filter(
            status='booked').count(),
        'sold_properties': properties.filter(
            status='sold').count(),
        'rented_properties': properties.filter(
            status='rented').count(),
        'total_agents': agents.count(),
        'active_agents': agents.filter(is_active=True).count(),
        'total_clients': clients.count(),
        'total_visits': visits.count(),
        'upcoming_visits': visits.filter(
            status='scheduled', scheduled_at__gte=now).count(),
        'visits_today': visits.filter(
            scheduled_at__date=today).count(),
        'total_inquiries': inquiries.count(),
        'new_inquiries': inquiries.filter(status='new').count(),
        'total_deals': deals.count(),
        'completed_deals': deals.filter(
            status='completed').count(),
        'pending_deals': deals.filter(status='pending').count(),
        'total_deal_value': Deal.total_completed_value(),
        'properties_by_type': [
            (label, properties.filter(
                property_type=value).count())
            for value, label in Property.TYPE_CHOICES
            if properties.filter(property_type=value).exists()],
        'properties_by_status': [
            (label, properties.filter(status=value).count())
            for value, label in Property.STATUS_CHOICES],
        'deals_by_status': [
            (label, deals.filter(status=value).count())
            for value, label in Deal.STATUS_CHOICES],
        'upcoming_list': visits.filter(
            status='scheduled', scheduled_at__gte=now).order_by(
            'scheduled_at')[:5],
        'recent_properties': properties.order_by(
            '-created_at')[:5],
        'recent_inquiries': inquiries.order_by(
            '-created_at')[:5],
        'recent_deals': deals.order_by('-created_at')[:5],
        'today': today,
    }
    return render(request, 'realestate/dashboard.html', context)


# ---- Properties ----------------------------------------------------

def property_list(request):
    query = request.GET.get('q', '').strip()
    property_type = request.GET.get('type', '')
    purpose = request.GET.get('purpose', '')
    status = request.GET.get('status', '')
    properties = Property.objects.select_related('agent')
    if query:
        properties = properties.filter(
            Q(title__icontains=query)
            | Q(location__icontains=query)
            | Q(agent__name__icontains=query))
    if property_type in dict(Property.TYPE_CHOICES):
        properties = properties.filter(
            property_type=property_type)
    if purpose in dict(Property.PURPOSE_CHOICES):
        properties = properties.filter(purpose=purpose)
    if status in dict(Property.STATUS_CHOICES):
        properties = properties.filter(status=status)
    context = {
        'properties': properties,
        'query': query,
        'type_choices': Property.TYPE_CHOICES,
        'type_filter': property_type,
        'purpose_choices': Property.PURPOSE_CHOICES,
        'purpose_filter': purpose,
        'status_choices': Property.STATUS_CHOICES,
        'status_filter': status,
    }
    return render(request, 'realestate/property_list.html',
                  context)


def property_detail(request, pk):
    prop = get_object_or_404(
        Property.objects.select_related('agent'), pk=pk)
    context = {
        'property': prop,
        'visits': prop.visits.select_related(
            'client', 'agent').order_by('scheduled_at'),
        'inquiries': prop.inquiries.select_related(
            'client').order_by('-created_at'),
        'deals': prop.deals.select_related(
            'client', 'agent').order_by('-deal_date'),
    }
    return render(request, 'realestate/property_detail.html',
                  context)


def property_create(request, agent_pk=None):
    agent = None
    if agent_pk is not None:
        agent = get_object_or_404(Agent, pk=agent_pk)
    form = PropertyForm(request.POST or None, agent=agent)
    if request.method == 'POST' and form.is_valid():
        try:
            prop = form.save()
        except Exception as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(
                request, f'Property "{prop.title}" listed.')
            return redirect(prop)
    title = (f'List Property for {agent.name}' if agent
             else 'List a Property')
    return render(request, 'realestate/property_form.html',
                  {'form': form, 'title': title, 'agent': agent})


def property_update(request, pk):
    prop = get_object_or_404(Property, pk=pk)
    form = PropertyForm(request.POST or None, instance=prop)
    if request.method == 'POST' and form.is_valid():
        try:
            form.save()
        except Exception as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(
                request, f'Property "{prop.title}" updated.')
            return redirect(prop)
    return render(request, 'realestate/property_form.html',
                  {'form': form,
                   'title': f'Edit Property "{prop.title}"'})


def property_delete(request, pk):
    prop = get_object_or_404(Property, pk=pk)
    if request.method == 'POST':
        name = str(prop)
        try:
            prop.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}": it still has deals.')
            return redirect('property_list')
        messages.success(request, f'Property "{name}" deleted.')
        return redirect('property_list')
    return render(request,
                  'realestate/property_confirm_delete.html',
                  {'property': prop})


# ---- Agents --------------------------------------------------------

def agent_list(request):
    query = request.GET.get('q', '').strip()
    agents = Agent.objects.all()
    if query:
        agents = agents.filter(
            Q(name__icontains=query)
            | Q(email__icontains=query)
            | Q(phone__icontains=query)
            | Q(agency__icontains=query))
    context = {'agents': agents, 'query': query}
    return render(request, 'realestate/agent_list.html', context)


def agent_detail(request, pk):
    agent = get_object_or_404(Agent, pk=pk)
    context = {
        'agent': agent,
        'properties': agent.properties.order_by('-listed_date'),
        'visits': agent.visits.select_related(
            'property', 'client').order_by('scheduled_at'),
        'deals': agent.deals.select_related(
            'property', 'client').order_by('-deal_date'),
    }
    return render(request, 'realestate/agent_detail.html', context)


def agent_create(request):
    form = AgentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        agent = form.save()
        messages.success(request, f'Agent "{agent.name}" added.')
        return redirect(agent)
    return render(request, 'realestate/agent_form.html',
                  {'form': form, 'title': 'Add Agent'})


def agent_update(request, pk):
    agent = get_object_or_404(Agent, pk=pk)
    form = AgentForm(request.POST or None, instance=agent)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request, f'Agent "{agent.name}" updated.')
        return redirect(agent)
    return render(request, 'realestate/agent_form.html',
                  {'form': form,
                   'title': f'Edit Agent "{agent.name}"'})


def agent_delete(request, pk):
    agent = get_object_or_404(Agent, pk=pk)
    if request.method == 'POST':
        name = str(agent)
        try:
            agent.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}": they still have '
                f'properties, visits or deals.')
            return redirect('agent_list')
        messages.success(request, f'Agent "{name}" deleted.')
        return redirect('agent_list')
    return render(request, 'realestate/agent_confirm_delete.html',
                  {'agent': agent})


# ---- Clients -------------------------------------------------------

def client_list(request):
    query = request.GET.get('q', '').strip()
    client_type = request.GET.get('type', '')
    clients = Client.objects.all()
    if query:
        clients = clients.filter(
            Q(name__icontains=query)
            | Q(email__icontains=query)
            | Q(phone__icontains=query)
            | Q(preferred_area__icontains=query))
    if client_type in dict(Client.CLIENT_TYPE_CHOICES):
        clients = clients.filter(client_type=client_type)
    context = {
        'clients': clients,
        'query': query,
        'type_choices': Client.CLIENT_TYPE_CHOICES,
        'type_filter': client_type,
    }
    return render(request, 'realestate/client_list.html', context)


def client_detail(request, pk):
    client = get_object_or_404(Client, pk=pk)
    context = {
        'client': client,
        'inquiries': client.inquiries.select_related(
            'property').order_by('-created_at'),
        'visits': client.visits.select_related(
            'property', 'agent').order_by('scheduled_at'),
        'deals': client.deals.select_related(
            'property', 'agent').order_by('-deal_date'),
    }
    return render(request, 'realestate/client_detail.html',
                  context)


def client_create(request):
    form = ClientForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        client = form.save()
        messages.success(
            request, f'Client "{client.name}" registered.')
        return redirect(client)
    return render(request, 'realestate/client_form.html',
                  {'form': form, 'title': 'Register Client'})


def client_update(request, pk):
    client = get_object_or_404(Client, pk=pk)
    form = ClientForm(request.POST or None, instance=client)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request, f'Client "{client.name}" updated.')
        return redirect(client)
    return render(request, 'realestate/client_form.html',
                  {'form': form,
                   'title': f'Edit Client "{client.name}"'})


def client_delete(request, pk):
    client = get_object_or_404(Client, pk=pk)
    if request.method == 'POST':
        name = str(client)
        client.delete()
        messages.success(request, f'Client "{name}" deleted.')
        return redirect('client_list')
    return render(request, 'realestate/client_confirm_delete.html',
                  {'client': client})


# ---- Inquiries -----------------------------------------------------

def inquiry_list(request):
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    property_id = request.GET.get('property', '')
    inquiries = Inquiry.objects.select_related(
        'property', 'client')
    if query:
        inquiries = inquiries.filter(
            Q(name__icontains=query)
            | Q(email__icontains=query)
            | Q(phone__icontains=query)
            | Q(property__title__icontains=query))
    if status in dict(Inquiry.STATUS_CHOICES):
        inquiries = inquiries.filter(status=status)
    if property_id:
        inquiries = inquiries.filter(property_id=property_id)
    context = {
        'inquiries': inquiries,
        'query': query,
        'status_choices': Inquiry.STATUS_CHOICES,
        'status_filter': status,
        'properties': Property.objects.all(),
        'selected_property': property_id,
    }
    return render(request, 'realestate/inquiry_list.html',
                  context)


def inquiry_detail(request, pk):
    inquiry = get_object_or_404(
        Inquiry.objects.select_related('property', 'client'),
        pk=pk)
    return render(request, 'realestate/inquiry_detail.html',
                  {'inquiry': inquiry})


def inquiry_create(request, property_pk=None, client_pk=None):
    prop = None
    client = None
    if property_pk is not None:
        prop = get_object_or_404(Property, pk=property_pk)
    if client_pk is not None:
        client = get_object_or_404(Client, pk=client_pk)
    form = InquiryForm(request.POST or None, property=prop,
                       client=client)
    if request.method == 'POST' and form.is_valid():
        try:
            inquiry = form.save()
        except Exception as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(
                request,
                f'Inquiry from "{inquiry.name}" saved.')
            return redirect(inquiry)
    if prop and client:
        title = (f'New Inquiry: {client.name} about '
                 f'"{prop.title}"')
    elif prop:
        title = f'New Inquiry about "{prop.title}"'
    elif client:
        title = f'New Inquiry from {client.name}'
    else:
        title = 'New Inquiry'
    return render(request, 'realestate/inquiry_form.html',
                  {'form': form, 'title': title,
                   'property': prop, 'client': client})


def inquiry_update(request, pk):
    inquiry = get_object_or_404(Inquiry, pk=pk)
    form = InquiryForm(request.POST or None, instance=inquiry)
    if request.method == 'POST' and form.is_valid():
        try:
            form.save()
        except Exception as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, 'Inquiry updated.')
            return redirect(inquiry)
    return render(request, 'realestate/inquiry_form.html',
                  {'form': form,
                   'title': f'Edit Inquiry — {inquiry.name}',
                   'property': inquiry.property,
                   'client': inquiry.client})


def inquiry_delete(request, pk):
    inquiry = get_object_or_404(Inquiry, pk=pk)
    if request.method == 'POST':
        name = str(inquiry)
        prop = inquiry.property
        inquiry.delete()
        messages.success(
            request, f'Inquiry "{name}" deleted.')
        return redirect(prop)
    return render(request,
                  'realestate/inquiry_confirm_delete.html',
                  {'inquiry': inquiry})


# ---- Site visits ---------------------------------------------------

def visit_list(request):
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    visits = SiteVisit.objects.select_related(
        'property', 'client', 'agent')
    if query:
        visits = visits.filter(
            Q(property__title__icontains=query)
            | Q(client__name__icontains=query)
            | Q(agent__name__icontains=query))
    if status in dict(SiteVisit.STATUS_CHOICES):
        visits = visits.filter(status=status)
    context = {
        'visits': visits,
        'query': query,
        'status_choices': SiteVisit.STATUS_CHOICES,
        'status_filter': status,
    }
    return render(request, 'realestate/visit_list.html', context)


def visit_detail(request, pk):
    visit = get_object_or_404(
        SiteVisit.objects.select_related(
            'property', 'client', 'agent'), pk=pk)
    return render(request, 'realestate/visit_detail.html',
                  {'visit': visit})


def visit_create(request, property_pk=None, client_pk=None):
    prop = None
    client = None
    if property_pk is not None:
        prop = get_object_or_404(Property, pk=property_pk)
    if client_pk is not None:
        client = get_object_or_404(Client, pk=client_pk)
    form = SiteVisitForm(request.POST or None, property=prop,
                         client=client)
    if request.method == 'POST' and form.is_valid():
        try:
            visit = form.save()
        except Exception as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(
                request,
                f'Site visit booked for '
                f'"{visit.client.name}".')
            return redirect(visit)
    if prop and client:
        title = (f'Book Site Visit: {client.name} — '
                 f'"{prop.title}"')
    elif prop:
        title = f'Book Site Visit — "{prop.title}"'
    elif client:
        title = f'Book Site Visit for {client.name}'
    else:
        title = 'Book Site Visit'
    return render(request, 'realestate/visit_form.html',
                  {'form': form, 'title': title,
                   'property': prop, 'client': client})


def visit_update(request, pk):
    visit = get_object_or_404(SiteVisit, pk=pk)
    form = SiteVisitForm(request.POST or None, instance=visit)
    if request.method == 'POST' and form.is_valid():
        try:
            form.save()
        except Exception as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, 'Site visit updated.')
            return redirect(visit)
    return render(request, 'realestate/visit_form.html',
                  {'form': form,
                   'title': f'Edit Site Visit — '
                            f'{visit.client.name}',
                   'property': visit.property,
                   'client': visit.client})


def visit_delete(request, pk):
    visit = get_object_or_404(SiteVisit, pk=pk)
    if request.method == 'POST':
        name = str(visit)
        prop = visit.property
        visit.delete()
        messages.success(
            request, f'Site visit "{name}" deleted.')
        return redirect(prop)
    return render(request, 'realestate/visit_confirm_delete.html',
                  {'visit': visit})


def visit_mark(request, pk, result):
    """Mark a scheduled visit completed / cancelled / no-show,
    in one click."""
    visit = get_object_or_404(SiteVisit, pk=pk)
    if result not in ('completed', 'cancelled', 'no_show'):
        messages.error(request, 'Unknown visit result.')
        return redirect(visit)
    if request.method == 'POST':
        if visit.is_completed:
            messages.error(
                request, 'This visit is already completed.')
            return redirect(visit)
        visit.status = result
        try:
            visit.save()
        except Exception as exc:
            messages.error(request, str(exc))
            return redirect(visit)
        messages.success(
            request,
            f'Site visit marked as '
            f'{visit.get_status_display().lower()}.')
        return redirect(visit)
    return render(request, 'realestate/visit_confirm_mark.html',
                  {'visit': visit, 'result': result})


# ---- Deals ---------------------------------------------------------

def deal_list(request):
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    deals = Deal.objects.select_related(
        'property', 'client', 'agent')
    if query:
        deals = deals.filter(
            Q(property__title__icontains=query)
            | Q(client__name__icontains=query)
            | Q(agent__name__icontains=query))
    if status in dict(Deal.STATUS_CHOICES):
        deals = deals.filter(status=status)
    context = {
        'deals': deals,
        'query': query,
        'status_choices': Deal.STATUS_CHOICES,
        'status_filter': status,
    }
    return render(request, 'realestate/deal_list.html', context)


def deal_detail(request, pk):
    deal = get_object_or_404(
        Deal.objects.select_related('property', 'client', 'agent'),
        pk=pk)
    return render(request, 'realestate/deal_detail.html',
                  {'deal': deal})


def deal_create(request, property_pk=None, client_pk=None):
    prop = None
    client = None
    if property_pk is not None:
        prop = get_object_or_404(Property, pk=property_pk)
    if client_pk is not None:
        client = get_object_or_404(Client, pk=client_pk)
    form = DealForm(request.POST or None, property=prop,
                    client=client)
    if request.method == 'POST' and form.is_valid():
        try:
            deal = form.save()
        except Exception as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(
                request,
                f'Deal for "{deal.property.title}" saved.')
            return redirect(deal)
    if prop and client:
        title = (f'New Deal: {client.name} — '
                 f'"{prop.title}"')
    elif prop:
        title = f'New Deal — "{prop.title}"'
    elif client:
        title = f'New Deal for {client.name}'
    else:
        title = 'New Deal'
    return render(request, 'realestate/deal_form.html',
                  {'form': form, 'title': title,
                   'property': prop, 'client': client})


def deal_update(request, pk):
    deal = get_object_or_404(Deal, pk=pk)
    form = DealForm(request.POST or None, instance=deal)
    if request.method == 'POST' and form.is_valid():
        try:
            form.save()
        except Exception as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, 'Deal updated.')
            return redirect(deal)
    return render(request, 'realestate/deal_form.html',
                  {'form': form,
                   'title': f'Edit Deal — '
                            f'{deal.property.title}',
                   'property': deal.property,
                   'client': deal.client})


def deal_delete(request, pk):
    deal = get_object_or_404(Deal, pk=pk)
    if request.method == 'POST':
        name = str(deal)
        prop = deal.property
        deal.delete()
        messages.success(request, f'Deal "{name}" deleted.')
        return redirect(prop)
    return render(request, 'realestate/deal_confirm_delete.html',
                  {'deal': deal})


def deal_mark(request, pk, result):
    """Mark a pending deal completed or cancelled, in one
    click. Completing a deal marks the property Sold (sale)
    or Rented (rent)."""
    deal = get_object_or_404(Deal, pk=pk)
    if result not in ('completed', 'cancelled'):
        messages.error(request, 'Unknown deal result.')
        return redirect(deal)
    if request.method == 'POST':
        if deal.is_completed:
            messages.error(
                request, 'This deal is already completed.')
            return redirect(deal)
        deal.status = result
        try:
            deal.save()
        except Exception as exc:
            messages.error(request, str(exc))
            return redirect(deal)
        messages.success(
            request,
            f'Deal marked as {deal.get_status_display().lower()}.')
        return redirect(deal)
    return render(request, 'realestate/deal_confirm_mark.html',
                  {'deal': deal, 'result': result})
