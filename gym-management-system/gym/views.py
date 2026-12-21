"""Views for the Gym Management System."""
from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Q, Sum
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (ClassBookingForm, GymClassForm, MemberForm,
                    MembershipForm, MembershipPlanForm, PaymentForm,
                    TrainerForm)
from .models import (ClassBooking, GymClass, Member, Membership,
                     MembershipPlan, Payment, Trainer)


def dashboard(request):
    """Home page: member, membership and income stats, today's
    classes, memberships expiring soon, and recent activity."""
    today = timezone.localdate()
    month_start = today.replace(day=1)
    monthly_income = Payment.objects.filter(
        status='paid', payment_date__gte=month_start).aggregate(
        total=Sum('amount'))['total'] or Decimal('0.00')
    expiring_soon = Membership.objects.filter(
        status='active', end_date__gte=today,
        end_date__lte=today + timedelta(days=7)).select_related(
        'member', 'plan').order_by('end_date')
    context = {
        'total_members': Member.objects.count(),
        'total_trainers': Trainer.objects.count(),
        'total_plans': MembershipPlan.objects.count(),
        'total_memberships': Membership.objects.count(),
        'active_memberships': Membership.objects.filter(
            status='active', start_date__lte=today,
            end_date__gte=today).count(),
        'expired_memberships': Membership.objects.filter(
            status='expired').count(),
        'total_classes': GymClass.objects.count(),
        'todays_classes': GymClass.objects.filter(
            day_of_week=today.weekday()).select_related('trainer'),
        'total_bookings': ClassBooking.objects.count(),
        'active_bookings': ClassBooking.objects.filter(
            status='booked').count(),
        'monthly_income': monthly_income,
        'total_income': Payment.objects.filter(
            status='paid').aggregate(
            total=Sum('amount'))['total'] or Decimal('0.00'),
        'expiring_soon': expiring_soon,
        'recent_members': Member.objects.order_by(
            '-created_at')[:5],
        'recent_payments': Payment.objects.select_related(
            'membership__member', 'membership__plan').order_by(
            '-created_at')[:10],
        'plans': MembershipPlan.objects.all(),
        'today_name': today.strftime('%A'),
    }
    return render(request, 'gym/dashboard.html', context)


# ---- Membership plans --------------------------------------------

def plan_list(request):
    query = request.GET.get('q', '').strip()
    plans = MembershipPlan.objects.all()
    if query:
        plans = plans.filter(name__icontains=query)
    return render(request, 'gym/plan_list.html',
                  {'plans': plans, 'query': query})


def plan_create(request):
    form = MembershipPlanForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        plan = form.save()
        messages.success(request, f'Plan "{plan.name}" added.')
        return redirect('plan_list')
    return render(request, 'gym/plan_form.html',
                  {'form': form, 'title': 'Add Membership Plan'})


def plan_update(request, pk):
    plan = get_object_or_404(MembershipPlan, pk=pk)
    form = MembershipPlanForm(request.POST or None, instance=plan)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Plan "{plan.name}" updated.')
        return redirect('plan_list')
    return render(request, 'gym/plan_form.html',
                  {'form': form, 'title': f'Edit Plan "{plan.name}"'})


def plan_delete(request, pk):
    plan = get_object_or_404(MembershipPlan, pk=pk)
    if request.method == 'POST':
        name = plan.name
        try:
            plan.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}": it still has memberships.')
            return redirect('plan_list')
        messages.success(request, f'Plan "{name}" deleted.')
        return redirect('plan_list')
    return render(request, 'gym/plan_confirm_delete.html',
                  {'plan': plan})


# ---- Trainers ----------------------------------------------------

def trainer_list(request):
    query = request.GET.get('q', '').strip()
    trainers = Trainer.objects.all()
    if query:
        trainers = trainers.filter(
            Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(specialization__icontains=query)
            | Q(email__icontains=query))
    return render(request, 'gym/trainer_list.html',
                  {'trainers': trainers, 'query': query})


def trainer_detail(request, pk):
    trainer = get_object_or_404(Trainer, pk=pk)
    classes = trainer.classes.all()
    return render(request, 'gym/trainer_detail.html',
                  {'trainer': trainer, 'classes': classes})


def trainer_create(request):
    form = TrainerForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        trainer = form.save()
        messages.success(request, f'Trainer {trainer} added.')
        return redirect(trainer)
    return render(request, 'gym/trainer_form.html',
                  {'form': form, 'title': 'Add Trainer'})


def trainer_update(request, pk):
    trainer = get_object_or_404(Trainer, pk=pk)
    form = TrainerForm(request.POST or None, instance=trainer)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Trainer {trainer} updated.')
        return redirect(trainer)
    return render(request, 'gym/trainer_form.html',
                  {'form': form, 'title': f'Edit Trainer {trainer}'})


def trainer_delete(request, pk):
    trainer = get_object_or_404(Trainer, pk=pk)
    if request.method == 'POST':
        name = str(trainer)
        try:
            trainer.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete {name}: they still run classes.')
            return redirect('trainer_list')
        messages.success(request, f'Trainer {name} deleted.')
        return redirect('trainer_list')
    return render(request, 'gym/trainer_confirm_delete.html',
                  {'trainer': trainer})


# ---- Members -----------------------------------------------------

def member_list(request):
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    members = Member.objects.all()
    if query:
        members = members.filter(
            Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(email__icontains=query)
            | Q(phone__icontains=query))
    if status == 'active':
        today = timezone.localdate()
        members = members.filter(
            memberships__status='active',
            memberships__start_date__lte=today,
            memberships__end_date__gte=today).distinct()
    elif status == 'no_membership':
        members = members.filter(memberships__isnull=True)
    context = {'members': members, 'query': query,
               'selected_status': status}
    return render(request, 'gym/member_list.html', context)


def member_detail(request, pk):
    member = get_object_or_404(Member, pk=pk)
    memberships = member.memberships.select_related(
        'plan').order_by('-start_date')
    bookings = member.bookings.select_related(
        'gym_class').order_by('-booked_date')
    payments = Payment.objects.filter(
        membership__member=member).select_related(
        'membership__plan').order_by('-payment_date')
    return render(request, 'gym/member_detail.html',
                  {'member': member, 'memberships': memberships,
                   'bookings': bookings, 'payments': payments})


def member_create(request):
    form = MemberForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        member = form.save()
        messages.success(request, f'Member {member} registered.')
        return redirect(member)
    return render(request, 'gym/member_form.html',
                  {'form': form, 'title': 'Register Member'})


def member_update(request, pk):
    member = get_object_or_404(Member, pk=pk)
    form = MemberForm(request.POST or None, instance=member)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Member {member} updated.')
        return redirect(member)
    return render(request, 'gym/member_form.html',
                  {'form': form, 'title': f'Edit Member {member}'})


def member_delete(request, pk):
    member = get_object_or_404(Member, pk=pk)
    if request.method == 'POST':
        name = str(member)
        try:
            member.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete {name}: they have memberships or '
                'bookings on record.')
            return redirect('member_list')
        messages.success(request, f'Member {name} deleted.')
        return redirect('member_list')
    return render(request, 'gym/member_confirm_delete.html',
                  {'member': member})


# ---- Memberships -------------------------------------------------

def membership_list(request):
    status = request.GET.get('status', '')
    plan_id = request.GET.get('plan', '')
    memberships = Membership.objects.select_related('member', 'plan')
    if status in dict(Membership.STATUS_CHOICES):
        memberships = memberships.filter(status=status)
    if plan_id:
        memberships = memberships.filter(plan_id=plan_id)
    context = {
        'memberships': memberships,
        'status_choices': Membership.STATUS_CHOICES,
        'status_filter': status,
        'plans': MembershipPlan.objects.all(),
        'selected_plan': plan_id,
    }
    return render(request, 'gym/membership_list.html', context)


def membership_detail(request, pk):
    membership = get_object_or_404(
        Membership.objects.select_related('member', 'plan'), pk=pk)
    payments = membership.payments.all()
    return render(request, 'gym/membership_detail.html',
                  {'membership': membership, 'payments': payments})


def membership_create(request):
    form = MembershipForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        membership = form.save()
        messages.success(
            request,
            f'{membership.member} subscribed to '
            f'"{membership.plan.name}".')
        return redirect(membership)
    return render(request, 'gym/membership_form.html',
                  {'form': form, 'title': 'New Membership'})


def membership_update(request, pk):
    membership = get_object_or_404(Membership, pk=pk)
    form = MembershipForm(request.POST or None, instance=membership)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request, f'Membership #{membership.pk} updated.')
        return redirect(membership)
    return render(request, 'gym/membership_form.html',
                  {'form': form,
                   'title': f'Edit Membership #{membership.pk}'})


def membership_delete(request, pk):
    membership = get_object_or_404(Membership, pk=pk)
    if request.method == 'POST':
        try:
            membership.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete membership #{pk}: it has payments '
                'on record.')
            return redirect('membership_list')
        messages.success(request, f'Membership #{pk} deleted.')
        return redirect('membership_list')
    return render(request, 'gym/membership_confirm_delete.html',
                  {'membership': membership})


def membership_cancel(request, pk):
    membership = get_object_or_404(Membership, pk=pk)
    if request.method == 'POST':
        try:
            membership.cancel()
        except ValidationError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(
                request,
                f'Membership of {membership.member} cancelled.')
    return redirect(membership)


def membership_expire(request, pk):
    membership = get_object_or_404(Membership, pk=pk)
    if request.method == 'POST':
        try:
            membership.expire()
        except ValidationError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(
                request,
                f'Membership of {membership.member} marked expired.')
    return redirect(membership)


def membership_renew(request, pk):
    membership = get_object_or_404(Membership, pk=pk)
    if request.method == 'POST':
        try:
            new_membership = membership.renew()
        except ValidationError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(
                request,
                f'Renewed: new {new_membership.plan.name} '
                f'membership from {new_membership.start_date} to '
                f'{new_membership.end_date}.')
            return redirect(new_membership)
    return redirect(membership)


# ---- Classes -----------------------------------------------------

def class_list(request):
    query = request.GET.get('q', '').strip()
    day = request.GET.get('day', '')
    trainer_id = request.GET.get('trainer', '')
    classes = GymClass.objects.select_related('trainer')
    if query:
        classes = classes.filter(
            Q(name__icontains=query)
            | Q(trainer__first_name__icontains=query)
            | Q(trainer__last_name__icontains=query))
    if day in [str(d) for d, _ in GymClass.DAY_CHOICES]:
        classes = classes.filter(day_of_week=day)
    if trainer_id:
        classes = classes.filter(trainer_id=trainer_id)
    context = {
        'classes': classes,
        'query': query,
        'day_choices': GymClass.DAY_CHOICES,
        'selected_day': day,
        'trainers': Trainer.objects.all(),
        'selected_trainer': trainer_id,
    }
    return render(request, 'gym/class_list.html', context)


def class_detail(request, pk):
    gym_class = get_object_or_404(
        GymClass.objects.select_related('trainer'), pk=pk)
    bookings = gym_class.bookings.select_related(
        'member').order_by('-booked_date')
    return render(request, 'gym/class_detail.html',
                  {'gym_class': gym_class, 'bookings': bookings})


def class_create(request):
    form = GymClassForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        gym_class = form.save()
        messages.success(
            request, f'Class "{gym_class.name}" added.')
        return redirect(gym_class)
    return render(request, 'gym/class_form.html',
                  {'form': form, 'title': 'Add Class'})


def class_update(request, pk):
    gym_class = get_object_or_404(GymClass, pk=pk)
    form = GymClassForm(request.POST or None, instance=gym_class)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request, f'Class "{gym_class.name}" updated.')
        return redirect(gym_class)
    return render(request, 'gym/class_form.html',
                  {'form': form,
                   'title': f'Edit Class "{gym_class.name}"'})


def class_delete(request, pk):
    gym_class = get_object_or_404(GymClass, pk=pk)
    if request.method == 'POST':
        name = gym_class.name
        try:
            gym_class.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}": it has bookings on record.')
            return redirect('class_list')
        messages.success(request, f'Class "{name}" deleted.')
        return redirect('class_list')
    return render(request, 'gym/class_confirm_delete.html',
                  {'gym_class': gym_class})


# ---- Bookings ----------------------------------------------------

def booking_list(request):
    status = request.GET.get('status', '')
    class_id = request.GET.get('class', '')
    bookings = ClassBooking.objects.select_related(
        'member', 'gym_class')
    if status in dict(ClassBooking.STATUS_CHOICES):
        bookings = bookings.filter(status=status)
    if class_id:
        bookings = bookings.filter(gym_class_id=class_id)
    context = {
        'bookings': bookings,
        'status_choices': ClassBooking.STATUS_CHOICES,
        'status_filter': status,
        'classes': GymClass.objects.all(),
        'selected_class': class_id,
    }
    return render(request, 'gym/booking_list.html', context)


def booking_detail(request, pk):
    booking = get_object_or_404(
        ClassBooking.objects.select_related('member', 'gym_class'),
        pk=pk)
    return render(request, 'gym/booking_detail.html',
                  {'booking': booking})


def booking_create(request):
    form = ClassBookingForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        booking = form.save()
        messages.success(
            request,
            f'{booking.member} booked "{booking.gym_class.name}".')
        return redirect(booking)
    return render(request, 'gym/booking_form.html',
                  {'form': form, 'title': 'New Booking'})


def booking_update(request, pk):
    booking = get_object_or_404(ClassBooking, pk=pk)
    form = ClassBookingForm(request.POST or None, instance=booking)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Booking #{booking.pk} updated.')
        return redirect(booking)
    return render(request, 'gym/booking_form.html',
                  {'form': form,
                   'title': f'Edit Booking #{booking.pk}'})


def booking_delete(request, pk):
    booking = get_object_or_404(ClassBooking, pk=pk)
    if request.method == 'POST':
        booking.delete()
        messages.success(request, f'Booking #{pk} deleted.')
        return redirect('booking_list')
    return render(request, 'gym/booking_confirm_delete.html',
                  {'booking': booking})


def booking_cancel(request, pk):
    booking = get_object_or_404(ClassBooking, pk=pk)
    if request.method == 'POST':
        try:
            booking.cancel()
        except ValidationError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(
                request,
                f'Booking for {booking.member} cancelled.')
    return redirect(booking)


def booking_attend(request, pk):
    booking = get_object_or_404(ClassBooking, pk=pk)
    if request.method == 'POST':
        try:
            booking.mark_attended()
        except ValidationError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(
                request,
                f'{booking.member} attended '
                f'"{booking.gym_class.name}".')
    return redirect(booking)


# ---- Payments ----------------------------------------------------

def payment_list(request):
    status = request.GET.get('status', '')
    method = request.GET.get('method', '')
    payments = Payment.objects.select_related(
        'membership__member', 'membership__plan')
    if status in dict(Payment.STATUS_CHOICES):
        payments = payments.filter(status=status)
    if method in dict(Payment.METHOD_CHOICES):
        payments = payments.filter(method=method)
    context = {
        'payments': payments,
        'status_choices': Payment.STATUS_CHOICES,
        'status_filter': status,
        'method_choices': Payment.METHOD_CHOICES,
        'method_filter': method,
    }
    return render(request, 'gym/payment_list.html', context)


def payment_create(request):
    form = PaymentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        payment = form.save()
        messages.success(
            request,
            f'Payment of ৳{payment.amount} recorded for '
            f'{payment.membership.member}.')
        return redirect(payment.membership)
    return render(request, 'gym/payment_form.html',
                  {'form': form, 'title': 'Record Payment'})


def payment_update(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    form = PaymentForm(request.POST or None, instance=payment)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Payment #{payment.pk} updated.')
        return redirect(payment.membership)
    return render(request, 'gym/payment_form.html',
                  {'form': form,
                   'title': f'Edit Payment #{payment.pk}'})


def payment_delete(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    membership = payment.membership
    if request.method == 'POST':
        payment.delete()
        messages.success(request, f'Payment #{pk} deleted.')
        return redirect(membership)
    return render(request, 'gym/payment_confirm_delete.html',
                  {'payment': payment})


def payment_mark_paid(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    if request.method == 'POST':
        try:
            payment.mark_paid()
        except ValidationError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(
                request,
                f'Payment of ৳{payment.amount} marked as paid.')
    return redirect(payment.membership)
