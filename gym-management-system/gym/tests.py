"""Tests for the Gym Management System."""
from datetime import date, time, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import (ClassBooking, GymClass, Member, Membership,
                     MembershipPlan, Payment, Trainer, add_months)


def today():
    return timezone.localdate()


class MembershipPlanModelTests(TestCase):
    def test_plan_str(self):
        plan = MembershipPlan.objects.create(
            name='Monthly', duration_months=1, fee='3000.00')
        self.assertEqual(str(plan), 'Monthly — ৳3000.00 / 1 mo')

    def test_plan_name_must_be_unique(self):
        MembershipPlan.objects.create(
            name='Monthly', duration_months=1, fee='3000.00')
        with self.assertRaises(ValidationError):
            MembershipPlan.objects.create(
                name='Monthly', duration_months=3, fee='8000.00')

    def test_negative_fee_rejected(self):
        with self.assertRaises(ValidationError):
            MembershipPlan.objects.create(
                name='Bad', duration_months=1, fee='-100.00')

    def test_zero_fee_allowed_for_free_plan(self):
        plan = MembershipPlan.objects.create(
            name='Trial', duration_months=1, fee='0.00')
        self.assertEqual(plan.fee, Decimal('0.00'))

    def test_duration_must_be_at_least_one_month(self):
        with self.assertRaises(ValidationError):
            MembershipPlan.objects.create(
                name='Bad', duration_months=0, fee='1000.00')

    def test_end_date_for_one_month(self):
        plan = MembershipPlan.objects.create(
            name='Monthly', duration_months=1, fee='3000.00')
        self.assertEqual(plan.end_date_for(date(2026, 12, 1)),
                         date(2026, 12, 31))

    def test_end_date_for_three_months_clamps_short_month(self):
        plan = MembershipPlan.objects.create(
            name='Quarterly', duration_months=3, fee='8000.00')
        # 31 Jan + 3 months clamps to 30 Apr, minus one day.
        self.assertEqual(plan.end_date_for(date(2026, 1, 31)),
                         date(2026, 4, 29))

    def test_add_months_year_rollover(self):
        self.assertEqual(add_months(date(2026, 12, 15), 2),
                         date(2027, 2, 15))


class TrainerModelTests(TestCase):
    def test_trainer_str(self):
        trainer = Trainer.objects.create(
            first_name='Rahim', last_name='Uddin',
            phone='01911111111', email='rahim@example.com',
            specialization='Strength')
        self.assertEqual(str(trainer), 'Rahim Uddin')

    def test_trainer_email_must_be_unique(self):
        Trainer.objects.create(
            first_name='Rahim', last_name='Uddin',
            phone='01911111111', email='rahim@example.com',
            specialization='Strength')
        with self.assertRaises(ValidationError):
            Trainer.objects.create(
                first_name='Karim', last_name='Ali',
                phone='01922222222', email='rahim@example.com',
                specialization='Yoga')

    def test_trainer_starts_with_no_classes(self):
        trainer = Trainer.objects.create(
            first_name='Rahim', last_name='Uddin',
            phone='01911111111', email='rahim@example.com',
            specialization='Strength')
        self.assertEqual(trainer.class_count, 0)


class MemberModelTests(TestCase):
    def test_member_str(self):
        member = Member.objects.create(
            first_name='Ayesha', last_name='Khan',
            phone='01833333333', email='ayesha@example.com')
        self.assertEqual(str(member), 'Ayesha Khan')

    def test_member_email_must_be_unique(self):
        Member.objects.create(
            first_name='Ayesha', last_name='Khan',
            phone='01833333333', email='ayesha@example.com')
        with self.assertRaises(ValidationError):
            Member.objects.create(
                first_name='Nusrat', last_name='Jahan',
                phone='01555555555', email='ayesha@example.com')

    def test_member_starts_with_no_membership(self):
        member = Member.objects.create(
            first_name='Ayesha', last_name='Khan',
            phone='01833333333', email='ayesha@example.com')
        self.assertFalse(member.has_active_membership)
        self.assertEqual(member.membership_status, 'No membership')
        self.assertEqual(member.total_paid, Decimal('0.00'))

    def test_future_date_of_birth_rejected(self):
        with self.assertRaises(ValidationError):
            Member.objects.create(
                first_name='Future', last_name='Person',
                phone='01833333333', email='future@example.com',
                date_of_birth=today() + timedelta(days=1))

    def test_member_age(self):
        member = Member.objects.create(
            first_name='Ayesha', last_name='Khan',
            phone='01833333333', email='ayesha@example.com',
            date_of_birth=date(2000, 6, 15))
        self.assertIsNotNone(member.age)
        self.assertGreater(member.age, 20)


class MembershipModelTests(TestCase):
    def setUp(self):
        self.plan = MembershipPlan.objects.create(
            name='Monthly', duration_months=1, fee='3000.00')
        self.quarterly = MembershipPlan.objects.create(
            name='Quarterly', duration_months=3, fee='8000.00')
        self.member = Member.objects.create(
            first_name='Tanvir', last_name='Ahmed',
            phone='01944444444', email='tanvir@example.com')
        self.other_member = Member.objects.create(
            first_name='Sakib', last_name='Hossain',
            phone='01666666666', email='sakib@example.com')

    def make_membership(self, member=None, plan=None, **kwargs):
        defaults = {'start_date': today() - timedelta(days=10)}
        defaults.update(kwargs)
        return Membership.objects.create(
            member=member or self.member, plan=plan or self.plan,
            **defaults)

    def test_membership_end_date_auto_calculated(self):
        membership = self.make_membership(
            start_date=date(2026, 12, 1))
        self.assertEqual(membership.end_date, date(2026, 12, 31))

    def test_quarterly_end_date_auto_calculated(self):
        membership = self.make_membership(
            plan=self.quarterly, start_date=date(2026, 12, 1))
        self.assertEqual(membership.end_date, date(2027, 2, 28))

    def test_explicit_end_date_kept(self):
        membership = self.make_membership(
            end_date=date(2027, 1, 15))
        self.assertEqual(membership.end_date, date(2027, 1, 15))

    def test_end_date_must_be_after_start_date(self):
        with self.assertRaises(ValidationError):
            self.make_membership(
                start_date=date(2026, 12, 10),
                end_date=date(2026, 12, 10))

    def test_membership_is_active_inside_range(self):
        membership = self.make_membership()
        self.assertTrue(membership.is_active)
        self.assertEqual(membership.member.membership_status,
                         'Active')

    def test_membership_expired_by_date(self):
        membership = self.make_membership(
            start_date=today() - timedelta(days=60))
        self.assertFalse(membership.is_active)
        self.assertTrue(membership.is_expired)
        self.assertEqual(membership.days_left, 0)

    def test_overlapping_membership_blocked(self):
        self.make_membership()
        with self.assertRaises(ValidationError):
            self.make_membership(start_date=today())

    def test_non_overlapping_membership_allowed(self):
        self.make_membership(
            start_date=today() - timedelta(days=60))
        second = self.make_membership(start_date=today())
        self.assertEqual(second.member, self.member)

    def test_same_plan_other_member_allowed(self):
        self.make_membership()
        second = self.make_membership(member=self.other_member)
        self.assertEqual(second.member, self.other_member)

    def test_cancelled_membership_does_not_block_new_one(self):
        first = self.make_membership()
        first.cancel()
        second = self.make_membership(start_date=today())
        self.assertEqual(second.member, self.member)

    def test_cancel_active_membership(self):
        membership = self.make_membership()
        membership.cancel()
        self.assertEqual(membership.status, 'cancelled')

    def test_cancel_expired_rejected(self):
        membership = self.make_membership()
        membership.expire()
        with self.assertRaises(ValidationError):
            membership.cancel()

    def test_expire_active_membership(self):
        membership = self.make_membership()
        membership.expire()
        self.assertEqual(membership.status, 'expired')

    def test_renew_creates_next_membership(self):
        membership = self.make_membership()
        renewed = membership.renew()
        self.assertEqual(renewed.start_date,
                         membership.end_date + timedelta(days=1))
        self.assertEqual(renewed.plan, self.plan)
        self.assertEqual(renewed.member, self.member)
        self.assertEqual(renewed.status, 'active')

    def test_renew_cancelled_rejected(self):
        membership = self.make_membership()
        membership.cancel()
        with self.assertRaises(ValidationError):
            membership.renew()

    def test_fee_and_balance(self):
        membership = self.make_membership()
        self.assertEqual(membership.fee, Decimal('3000.00'))
        self.assertEqual(membership.amount_paid, Decimal('0.00'))
        self.assertEqual(membership.balance_due, Decimal('3000.00'))
        self.assertFalse(membership.is_fully_paid)

    def test_partial_payment_updates_balance(self):
        membership = self.make_membership()
        Payment.objects.create(
            membership=membership, amount='1000.00')
        membership.refresh_from_db()
        self.assertEqual(membership.amount_paid, Decimal('1000.00'))
        self.assertEqual(membership.balance_due, Decimal('2000.00'))
        self.assertFalse(membership.is_fully_paid)

    def test_full_payment_clears_balance(self):
        membership = self.make_membership()
        Payment.objects.create(
            membership=membership, amount='3000.00')
        membership.refresh_from_db()
        self.assertTrue(membership.is_fully_paid)
        self.assertEqual(membership.balance_due, Decimal('0.00'))

    def test_days_left_counts_down(self):
        membership = self.make_membership()
        expected = (membership.end_date - today()).days
        self.assertEqual(membership.days_left, expected)
        self.assertGreater(membership.days_left, 0)


class GymClassModelTests(TestCase):
    def setUp(self):
        self.trainer = Trainer.objects.create(
            first_name='Rahim', last_name='Uddin',
            phone='01911111111', email='rahim@example.com',
            specialization='Strength')
        self.other_trainer = Trainer.objects.create(
            first_name='Karim', last_name='Ali',
            phone='01922222222', email='karim@example.com',
            specialization='Yoga')

    def make_class(self, trainer=None, **kwargs):
        defaults = {'name': 'Morning Strength', 'day_of_week': 0,
                    'start_time': time(7, 0), 'end_time': time(8, 0),
                    'capacity': 20}
        defaults.update(kwargs)
        return GymClass.objects.create(
            trainer=trainer or self.trainer, **defaults)

    def test_class_str(self):
        gym_class = self.make_class()
        self.assertEqual(str(gym_class),
                         'Morning Strength — Monday 07:00')

    def test_end_time_must_be_after_start_time(self):
        with self.assertRaises(ValidationError):
            self.make_class(name='Bad', start_time=time(9, 0),
                            end_time=time(8, 0))

    def test_equal_start_end_rejected(self):
        with self.assertRaises(ValidationError):
            self.make_class(name='Bad', start_time=time(9, 0),
                            end_time=time(9, 0))

    def test_capacity_must_be_at_least_one(self):
        with self.assertRaises(ValidationError):
            self.make_class(name='Bad', capacity=0)

    def test_trainer_double_booking_blocked(self):
        self.make_class()
        with self.assertRaises(ValidationError):
            self.make_class(name='Overlap', start_time=time(7, 30),
                            end_time=time(8, 30))

    def test_trainer_same_day_non_overlapping_allowed(self):
        self.make_class()
        second = self.make_class(
            name='Evening', start_time=time(18, 0),
            end_time=time(19, 0))
        self.assertEqual(second.trainer, self.trainer)

    def test_trainer_adjacent_classes_allowed(self):
        self.make_class()
        second = self.make_class(
            name='Next', start_time=time(8, 0),
            end_time=time(9, 0))
        self.assertEqual(second.trainer, self.trainer)

    def test_trainer_same_time_different_day_allowed(self):
        self.make_class()
        second = self.make_class(
            name='Tuesday Class', day_of_week=1)
        self.assertEqual(second.trainer, self.trainer)

    def test_other_trainer_same_time_allowed(self):
        self.make_class()
        second = self.make_class(trainer=self.other_trainer)
        self.assertEqual(second.trainer, self.other_trainer)

    def test_editing_own_class_does_not_clash_with_itself(self):
        gym_class = self.make_class()
        gym_class.capacity = 25
        gym_class.save()  # Must not raise for its own record.
        self.assertEqual(gym_class.capacity, 25)

    def test_is_today(self):
        gym_class = self.make_class(day_of_week=today().weekday())
        self.assertTrue(gym_class.is_today)
        other = self.make_class(
            name='Other Day',
            day_of_week=(today().weekday() + 1) % 7,
            start_time=time(18, 0), end_time=time(19, 0))
        self.assertFalse(other.is_today)

    def test_spots_left_and_is_full(self):
        gym_class = self.make_class(capacity=2)
        self.assertEqual(gym_class.spots_left, 2)
        self.assertFalse(gym_class.is_full)
        plan = MembershipPlan.objects.create(
            name='Monthly', duration_months=1, fee='3000.00')
        members = []
        for i, name in enumerate(['Ayesha', 'Sakib']):
            member = Member.objects.create(
                first_name=name, last_name='Khan',
                phone=f'0180000000{i}',
                email=f'{name.lower()}@example.com')
            Membership.objects.create(
                member=member, plan=plan,
                start_date=today() - timedelta(days=5))
            ClassBooking.objects.create(
                member=member, gym_class=gym_class)
            members.append(member)
        gym_class.refresh_from_db()
        self.assertEqual(gym_class.booked_count, 2)
        self.assertEqual(gym_class.spots_left, 0)
        self.assertTrue(gym_class.is_full)


class ClassBookingModelTests(TestCase):
    def setUp(self):
        self.plan = MembershipPlan.objects.create(
            name='Monthly', duration_months=1, fee='3000.00')
        self.trainer = Trainer.objects.create(
            first_name='Rahim', last_name='Uddin',
            phone='01911111111', email='rahim@example.com',
            specialization='Strength')
        self.gym_class = GymClass.objects.create(
            trainer=self.trainer, name='Morning Strength',
            day_of_week=0, start_time=time(7, 0),
            end_time=time(8, 0), capacity=2)
        self.member = Member.objects.create(
            first_name='Tanvir', last_name='Ahmed',
            phone='01944444444', email='tanvir@example.com')
        self.other_member = Member.objects.create(
            first_name='Sakib', last_name='Hossain',
            phone='01666666666', email='sakib@example.com')
        self.no_membership_member = Member.objects.create(
            first_name='Nusrat', last_name='Jahan',
            phone='01555555555', email='nusrat@example.com')
        Membership.objects.create(
            member=self.member, plan=self.plan,
            start_date=today() - timedelta(days=5))
        Membership.objects.create(
            member=self.other_member, plan=self.plan,
            start_date=today() - timedelta(days=5))

    def test_booking_str(self):
        booking = ClassBooking.objects.create(
            member=self.member, gym_class=self.gym_class)
        self.assertEqual(str(booking),
                         'Tanvir Ahmed booked Morning Strength')

    def test_booking_without_active_membership_blocked(self):
        with self.assertRaises(ValidationError):
            ClassBooking.objects.create(
                member=self.no_membership_member,
                gym_class=self.gym_class)

    def test_booking_with_expired_membership_blocked(self):
        expired_member = Member.objects.create(
            first_name='Expired', last_name='Member',
            phone='01700000000', email='expired@example.com')
        Membership.objects.create(
            member=expired_member, plan=self.plan,
            start_date=today() - timedelta(days=60))
        with self.assertRaises(ValidationError):
            ClassBooking.objects.create(
                member=expired_member, gym_class=self.gym_class)

    def test_duplicate_booking_blocked(self):
        ClassBooking.objects.create(
            member=self.member, gym_class=self.gym_class)
        with self.assertRaises(ValidationError):
            ClassBooking.objects.create(
                member=self.member, gym_class=self.gym_class)

    def test_duplicate_booking_blocked_at_db_level(self):
        ClassBooking.objects.create(
            member=self.member, gym_class=self.gym_class)
        with self.assertRaises((ValidationError, IntegrityError)):
            ClassBooking.objects.create(
                member=self.member, gym_class=self.gym_class)

    def test_other_member_same_class_allowed(self):
        ClassBooking.objects.create(
            member=self.member, gym_class=self.gym_class)
        second = ClassBooking.objects.create(
            member=self.other_member, gym_class=self.gym_class)
        self.assertEqual(second.member, self.other_member)

    def test_full_class_rejects_new_booking(self):
        ClassBooking.objects.create(
            member=self.member, gym_class=self.gym_class)
        ClassBooking.objects.create(
            member=self.other_member, gym_class=self.gym_class)
        third = Member.objects.create(
            first_name='Third', last_name='Person',
            phone='01711111111', email='third@example.com')
        Membership.objects.create(
            member=third, plan=self.plan,
            start_date=today() - timedelta(days=5))
        with self.assertRaises(ValidationError):
            ClassBooking.objects.create(
                member=third, gym_class=self.gym_class)

    def test_cancelled_booking_frees_a_spot(self):
        first = ClassBooking.objects.create(
            member=self.member, gym_class=self.gym_class)
        second = ClassBooking.objects.create(
            member=self.other_member, gym_class=self.gym_class)
        self.assertTrue(self.gym_class.is_full)
        first.cancel()
        self.gym_class.refresh_from_db()
        self.assertFalse(self.gym_class.is_full)
        self.assertEqual(self.gym_class.spots_left, 1)

    def test_cancel_booking(self):
        booking = ClassBooking.objects.create(
            member=self.member, gym_class=self.gym_class)
        booking.cancel()
        self.assertEqual(booking.status, 'cancelled')

    def test_cancel_cancelled_rejected(self):
        booking = ClassBooking.objects.create(
            member=self.member, gym_class=self.gym_class)
        booking.cancel()
        with self.assertRaises(ValidationError):
            booking.cancel()

    def test_mark_attended(self):
        booking = ClassBooking.objects.create(
            member=self.member, gym_class=self.gym_class)
        booking.mark_attended()
        self.assertEqual(booking.status, 'attended')

    def test_mark_attended_cancelled_rejected(self):
        booking = ClassBooking.objects.create(
            member=self.member, gym_class=self.gym_class)
        booking.cancel()
        with self.assertRaises(ValidationError):
            booking.mark_attended()


class PaymentModelTests(TestCase):
    def setUp(self):
        self.plan = MembershipPlan.objects.create(
            name='Monthly', duration_months=1, fee='3000.00')
        self.member = Member.objects.create(
            first_name='Tanvir', last_name='Ahmed',
            phone='01944444444', email='tanvir@example.com')
        self.membership = Membership.objects.create(
            member=self.member, plan=self.plan,
            start_date=today() - timedelta(days=5))

    def test_payment_str(self):
        payment = Payment.objects.create(
            membership=self.membership, amount='3000.00')
        self.assertEqual(
            str(payment), '৳3000.00 for Tanvir Ahmed (Paid)')

    def test_zero_amount_rejected(self):
        with self.assertRaises(ValidationError):
            Payment.objects.create(
                membership=self.membership, amount='0.00')

    def test_negative_amount_rejected(self):
        with self.assertRaises(ValidationError):
            Payment.objects.create(
                membership=self.membership, amount='-500.00')

    def test_overpayment_rejected(self):
        Payment.objects.create(
            membership=self.membership, amount='3000.00')
        with self.assertRaises(ValidationError):
            Payment.objects.create(
                membership=self.membership, amount='1.00')

    def test_partial_payments_up_to_fee_allowed(self):
        Payment.objects.create(
            membership=self.membership, amount='1000.00')
        second = Payment.objects.create(
            membership=self.membership, amount='2000.00')
        self.assertEqual(second.amount, Decimal('2000.00'))
        with self.assertRaises(ValidationError):
            Payment.objects.create(
                membership=self.membership, amount='0.01')

    def test_pending_payment_does_not_count_towards_paid(self):
        Payment.objects.create(
            membership=self.membership, amount='3000.00',
            status='pending')
        self.membership.refresh_from_db()
        self.assertEqual(self.membership.amount_paid,
                         Decimal('0.00'))
        self.assertEqual(self.membership.balance_due,
                         Decimal('3000.00'))

    def test_mark_paid(self):
        payment = Payment.objects.create(
            membership=self.membership, amount='3000.00',
            status='pending')
        payment.mark_paid()
        self.assertEqual(payment.status, 'paid')
        self.membership.refresh_from_db()
        self.assertEqual(self.membership.amount_paid,
                         Decimal('3000.00'))

    def test_mark_paid_already_paid_rejected(self):
        payment = Payment.objects.create(
            membership=self.membership, amount='3000.00')
        with self.assertRaises(ValidationError):
            payment.mark_paid()

    def test_member_total_paid_sums_memberships(self):
        Payment.objects.create(
            membership=self.membership, amount='1500.00')
        self.member.refresh_from_db()
        self.assertEqual(self.member.total_paid, Decimal('1500.00'))


class GymViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.plan = MembershipPlan.objects.create(
            name='Monthly', duration_months=1, fee='3000.00')
        self.trainer = Trainer.objects.create(
            first_name='Rahim', last_name='Uddin',
            phone='01911111111', email='rahim@example.com',
            specialization='Strength')
        self.member = Member.objects.create(
            first_name='Tanvir', last_name='Ahmed',
            phone='01944444444', email='tanvir@example.com')
        self.membership = Membership.objects.create(
            member=self.member, plan=self.plan,
            start_date=today() - timedelta(days=5))
        self.gym_class = GymClass.objects.create(
            trainer=self.trainer, name='Morning Strength',
            day_of_week=today().weekday(),
            start_time=time(7, 0), end_time=time(8, 0),
            capacity=20)

    def test_dashboard_returns_200(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Total Members')

    def test_dashboard_stats(self):
        Payment.objects.create(
            membership=self.membership, amount='3000.00')
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.context['total_members'], 1)
        self.assertEqual(response.context['total_trainers'], 1)
        self.assertEqual(response.context['active_memberships'], 1)
        self.assertEqual(response.context['monthly_income'],
                         Decimal('3000.00'))
        self.assertEqual(response.context['total_income'],
                         Decimal('3000.00'))
        self.assertEqual(len(response.context['todays_classes']), 1)

    def test_dashboard_monthly_income_excludes_last_month(self):
        Payment.objects.create(
            membership=self.membership, amount='3000.00',
            payment_date=today() - timedelta(days=40))
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.context['monthly_income'],
                         Decimal('0.00'))
        self.assertEqual(response.context['total_income'],
                         Decimal('3000.00'))

    def test_dashboard_expiring_soon(self):
        plan = self.plan
        member = Member.objects.create(
            first_name='Soon', last_name='Expiring',
            phone='01722222222', email='soon@example.com')
        Membership.objects.create(
            member=member, plan=plan,
            start_date=today() - timedelta(days=25))
        response = self.client.get(reverse('dashboard'))
        expiring = list(response.context['expiring_soon'])
        self.assertEqual(len(expiring), 1)
        self.assertEqual(expiring[0].member, member)

    def test_plan_pages_return_200(self):
        for url_name, kwargs in [
                ('plan_list', {}),
                ('plan_create', {}),
                ('plan_update', {'pk': self.plan.pk}),
                ('plan_delete', {'pk': self.plan.pk})]:
            response = self.client.get(reverse(url_name, kwargs=kwargs))
            self.assertEqual(response.status_code, 200, url_name)

    def test_trainer_pages_return_200(self):
        for url_name, kwargs in [
                ('trainer_list', {}),
                ('trainer_detail', {'pk': self.trainer.pk}),
                ('trainer_create', {}),
                ('trainer_update', {'pk': self.trainer.pk}),
                ('trainer_delete', {'pk': self.trainer.pk})]:
            response = self.client.get(reverse(url_name, kwargs=kwargs))
            self.assertEqual(response.status_code, 200, url_name)

    def test_member_pages_return_200(self):
        for url_name, kwargs in [
                ('member_list', {}),
                ('member_detail', {'pk': self.member.pk}),
                ('member_create', {}),
                ('member_update', {'pk': self.member.pk}),
                ('member_delete', {'pk': self.member.pk})]:
            response = self.client.get(reverse(url_name, kwargs=kwargs))
            self.assertEqual(response.status_code, 200, url_name)

    def test_membership_pages_return_200(self):
        for url_name, kwargs in [
                ('membership_list', {}),
                ('membership_detail', {'pk': self.membership.pk}),
                ('membership_create', {}),
                ('membership_update', {'pk': self.membership.pk}),
                ('membership_delete', {'pk': self.membership.pk})]:
            response = self.client.get(reverse(url_name, kwargs=kwargs))
            self.assertEqual(response.status_code, 200, url_name)

    def test_class_pages_return_200(self):
        for url_name, kwargs in [
                ('class_list', {}),
                ('class_detail', {'pk': self.gym_class.pk}),
                ('class_create', {}),
                ('class_update', {'pk': self.gym_class.pk}),
                ('class_delete', {'pk': self.gym_class.pk})]:
            response = self.client.get(reverse(url_name, kwargs=kwargs))
            self.assertEqual(response.status_code, 200, url_name)

    def test_booking_pages_return_200(self):
        booking = ClassBooking.objects.create(
            member=self.member, gym_class=self.gym_class)
        for url_name, kwargs in [
                ('booking_list', {}),
                ('booking_detail', {'pk': booking.pk}),
                ('booking_create', {}),
                ('booking_update', {'pk': booking.pk}),
                ('booking_delete', {'pk': booking.pk})]:
            response = self.client.get(reverse(url_name, kwargs=kwargs))
            self.assertEqual(response.status_code, 200, url_name)

    def test_payment_pages_return_200(self):
        payment = Payment.objects.create(
            membership=self.membership, amount='1000.00')
        for url_name, kwargs in [
                ('payment_list', {}),
                ('payment_create', {}),
                ('payment_update', {'pk': payment.pk}),
                ('payment_delete', {'pk': payment.pk})]:
            response = self.client.get(reverse(url_name, kwargs=kwargs))
            self.assertEqual(response.status_code, 200, url_name)

    def test_create_member_via_form(self):
        response = self.client.post(reverse('member_create'), {
            'first_name': 'Nusrat', 'last_name': 'Jahan',
            'phone': '01555555555', 'email': 'nusrat@example.com',
            'date_of_birth': '2001-05-10', 'gender': 'female',
            'address': ''})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Member.objects.filter(email='nusrat@example.com').exists())

    def test_create_plan_via_form(self):
        response = self.client.post(reverse('plan_create'), {
            'name': 'Yearly', 'duration_months': 12,
            'fee': '30000.00', 'description': ''})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            MembershipPlan.objects.filter(name='Yearly').exists())

    def test_negative_fee_form_rejected(self):
        response = self.client.post(reverse('plan_create'), {
            'name': 'Bad', 'duration_months': 1, 'fee': '-100.00',
            'description': ''})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            MembershipPlan.objects.filter(name='Bad').exists())

    def test_create_membership_via_form_auto_end_date(self):
        member = Member.objects.create(
            first_name='Sakib', last_name='Hossain',
            phone='01666666666', email='sakib@example.com')
        start = (today() - timedelta(days=5)).isoformat()
        response = self.client.post(reverse('membership_create'), {
            'member': member.pk, 'plan': self.plan.pk,
            'start_date': start, 'end_date': '',
            'status': 'active'})
        self.assertEqual(response.status_code, 302)
        created = Membership.objects.get(member=member)
        self.assertEqual(
            created.end_date,
            self.plan.end_date_for(today() - timedelta(days=5)))

    def test_overlapping_membership_form_rejected(self):
        response = self.client.post(reverse('membership_create'), {
            'member': self.member.pk, 'plan': self.plan.pk,
            'start_date': today().isoformat(), 'end_date': '',
            'status': 'active'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            Membership.objects.filter(member=self.member).count(), 1)
        self.assertContains(response, 'overlapping')

    def test_create_class_via_form(self):
        response = self.client.post(reverse('class_create'), {
            'name': 'Evening Yoga', 'trainer': self.trainer.pk,
            'day_of_week': 2, 'start_time': '18:00',
            'end_time': '19:00', 'capacity': 15,
            'description': ''})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            GymClass.objects.filter(name='Evening Yoga').exists())

    def test_trainer_overlap_form_rejected(self):
        response = self.client.post(reverse('class_create'), {
            'name': 'Overlap', 'trainer': self.trainer.pk,
            'day_of_week': today().weekday(),
            'start_time': '07:30', 'end_time': '08:30',
            'capacity': 10, 'description': ''})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            GymClass.objects.filter(name='Overlap').exists())
        self.assertContains(response, 'already runs')

    def test_create_booking_via_form(self):
        response = self.client.post(reverse('booking_create'), {
            'member': self.member.pk, 'gym_class': self.gym_class.pk,
            'status': 'booked'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(ClassBooking.objects.count(), 1)

    def test_duplicate_booking_form_rejected(self):
        ClassBooking.objects.create(
            member=self.member, gym_class=self.gym_class)
        response = self.client.post(reverse('booking_create'), {
            'member': self.member.pk, 'gym_class': self.gym_class.pk,
            'status': 'booked'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ClassBooking.objects.count(), 1)
        self.assertContains(response, 'already has a booking')

    def test_booking_without_membership_form_rejected(self):
        member = Member.objects.create(
            first_name='No', last_name='Membership',
            phone='01733333333', email='nomem@example.com')
        response = self.client.post(reverse('booking_create'), {
            'member': member.pk, 'gym_class': self.gym_class.pk,
            'status': 'booked'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ClassBooking.objects.count(), 0)
        self.assertContains(response, 'no active membership')

    def test_create_payment_via_form(self):
        response = self.client.post(reverse('payment_create'), {
            'membership': self.membership.pk, 'amount': '3000.00',
            'payment_date': today().isoformat(), 'method': 'bkash',
            'status': 'paid'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Payment.objects.count(), 1)

    def test_overpayment_form_rejected(self):
        Payment.objects.create(
            membership=self.membership, amount='3000.00')
        response = self.client.post(reverse('payment_create'), {
            'membership': self.membership.pk, 'amount': '500.00',
            'payment_date': today().isoformat(), 'method': 'cash',
            'status': 'paid'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Payment.objects.count(), 1)
        self.assertContains(response, 'exceed')

    def test_renew_action(self):
        response = self.client.post(
            reverse('membership_renew', args=[self.membership.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            Membership.objects.filter(member=self.member).count(), 2)
        renewed = Membership.objects.exclude(
            pk=self.membership.pk).get()
        self.assertEqual(
            renewed.start_date,
            self.membership.end_date + timedelta(days=1))

    def test_cancel_membership_action(self):
        response = self.client.post(
            reverse('membership_cancel', args=[self.membership.pk]))
        self.assertEqual(response.status_code, 302)
        self.membership.refresh_from_db()
        self.assertEqual(self.membership.status, 'cancelled')

    def test_booking_cancel_and_attend_actions(self):
        booking = ClassBooking.objects.create(
            member=self.member, gym_class=self.gym_class)
        response = self.client.post(
            reverse('booking_attend', args=[booking.pk]))
        self.assertEqual(response.status_code, 302)
        booking.refresh_from_db()
        self.assertEqual(booking.status, 'attended')
        response = self.client.post(
            reverse('booking_cancel', args=[booking.pk]))
        booking.refresh_from_db()
        # Attended bookings cannot be cancelled.
        self.assertEqual(booking.status, 'attended')

    def test_payment_mark_paid_action(self):
        payment = Payment.objects.create(
            membership=self.membership, amount='3000.00',
            status='pending')
        response = self.client.post(
            reverse('payment_mark_paid', args=[payment.pk]))
        self.assertEqual(response.status_code, 302)
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'paid')

    def test_member_list_search_and_filter(self):
        response = self.client.get(
            reverse('member_list'), {'q': 'Tanvir'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Tanvir Ahmed')
        response = self.client.get(
            reverse('member_list'), {'status': 'no_membership'})
        self.assertNotContains(response, 'Tanvir Ahmed')

    def test_class_list_day_filter(self):
        response = self.client.get(
            reverse('class_list'),
            {'day': str(today().weekday())})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Morning Strength')
        other_day = (today().weekday() + 1) % 7
        response = self.client.get(
            reverse('class_list'), {'day': str(other_day)})
        self.assertNotContains(response, 'Morning Strength')


class AdminTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_superuser(
            'admin', 'admin@example.com', 'password123')
        self.client.force_login(self.admin)
        self.plan = MembershipPlan.objects.create(
            name='Monthly', duration_months=1, fee='3000.00')
        self.trainer = Trainer.objects.create(
            first_name='Rahim', last_name='Uddin',
            phone='01911111111', email='rahim@example.com',
            specialization='Strength')
        self.member = Member.objects.create(
            first_name='Tanvir', last_name='Ahmed',
            phone='01944444444', email='tanvir@example.com')
        self.membership = Membership.objects.create(
            member=self.member, plan=self.plan,
            start_date=today() - timedelta(days=5))
        self.gym_class = GymClass.objects.create(
            trainer=self.trainer, name='Morning Strength',
            day_of_week=0, start_time=time(7, 0),
            end_time=time(8, 0), capacity=20)
        self.booking = ClassBooking.objects.create(
            member=self.member, gym_class=self.gym_class)
        self.payment = Payment.objects.create(
            membership=self.membership, amount='3000.00')

    def test_admin_index_returns_200(self):
        response = self.client.get(reverse('admin:index'))
        self.assertEqual(response.status_code, 200)

    def test_admin_plan_changelist_returns_200(self):
        response = self.client.get(
            reverse('admin:gym_membershipplan_changelist'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Monthly')

    def test_admin_trainer_changelist_returns_200(self):
        response = self.client.get(
            reverse('admin:gym_trainer_changelist'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Rahim')

    def test_admin_member_changelist_returns_200(self):
        response = self.client.get(
            reverse('admin:gym_member_changelist'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Tanvir')

    def test_admin_membership_changelist_returns_200(self):
        response = self.client.get(
            reverse('admin:gym_membership_changelist'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Tanvir')

    def test_admin_class_changelist_returns_200(self):
        response = self.client.get(
            reverse('admin:gym_gymclass_changelist'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Morning Strength')

    def test_admin_booking_changelist_returns_200(self):
        response = self.client.get(
            reverse('admin:gym_classbooking_changelist'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Tanvir')

    def test_admin_payment_changelist_returns_200(self):
        response = self.client.get(
            reverse('admin:gym_payment_changelist'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '3000')
