"""Forms for the Real Estate Management System."""
from django import forms

from .models import (Agent, Client, Deal, Inquiry, Property,
                     SiteVisit)


class AgentForm(forms.ModelForm):
    class Meta:
        model = Agent
        fields = ['name', 'email', 'phone', 'agency',
                  'commission_rate', 'is_active']


class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = ['name', 'email', 'phone', 'client_type',
                  'budget', 'preferred_area']


class PropertyForm(forms.ModelForm):
    class Meta:
        model = Property
        fields = ['title', 'property_type', 'purpose', 'price',
                  'area_sqft', 'bedrooms', 'bathrooms',
                  'location', 'address', 'status', 'agent',
                  'description', 'listed_date']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 2}),
            'description': forms.Textarea(attrs={'rows': 3}),
            'listed_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, agent=None, **kwargs):
        super().__init__(*args, **kwargs)
        if agent is not None:
            self.fields['agent'].initial = agent
            self.fields['agent'].queryset = Agent.objects.filter(
                pk=agent.pk)


class InquiryForm(forms.ModelForm):
    class Meta:
        model = Inquiry
        fields = ['property', 'client', 'name', 'email',
                  'phone', 'message', 'status']
        widgets = {
            'message': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, property=None, client=None,
                 **kwargs):
        super().__init__(*args, **kwargs)
        if property is not None:
            self.fields['property'].initial = property
            self.fields['property'].queryset = (
                Property.objects.filter(pk=property.pk))
        if client is not None:
            self.fields['client'].initial = client
            self.fields['client'].queryset = Client.objects.filter(
                pk=client.pk)


class SiteVisitForm(forms.ModelForm):
    class Meta:
        model = SiteVisit
        fields = ['property', 'client', 'agent', 'scheduled_at',
                  'status', 'notes']
        widgets = {
            'scheduled_at': forms.DateTimeInput(
                attrs={'type': 'datetime-local'}),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, property=None, client=None,
                 agent=None, **kwargs):
        super().__init__(*args, **kwargs)
        if property is not None:
            self.fields['property'].initial = property
            self.fields['property'].queryset = (
                Property.objects.filter(pk=property.pk))
        if client is not None:
            self.fields['client'].initial = client
            self.fields['client'].queryset = Client.objects.filter(
                pk=client.pk)
        if agent is not None:
            self.fields['agent'].initial = agent
            self.fields['agent'].queryset = Agent.objects.filter(
                pk=agent.pk)


class DealForm(forms.ModelForm):
    class Meta:
        model = Deal
        fields = ['property', 'client', 'agent',
                  'agreed_price', 'commission', 'deal_date',
                  'status', 'notes']
        widgets = {
            'deal_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, property=None, client=None,
                 agent=None, **kwargs):
        super().__init__(*args, **kwargs)
        if property is not None:
            self.fields['property'].initial = property
            self.fields['property'].queryset = (
                Property.objects.filter(pk=property.pk))
        if client is not None:
            self.fields['client'].initial = client
            self.fields['client'].queryset = Client.objects.filter(
                pk=client.pk)
        if agent is not None:
            self.fields['agent'].initial = agent
            self.fields['agent'].queryset = Agent.objects.filter(
                pk=agent.pk)
