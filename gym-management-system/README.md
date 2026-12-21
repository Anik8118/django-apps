# Gym Management System — Django App

A complete Django gym management system. Manage membership plans,
trainers, members, memberships, classes, class bookings and payments —
with a dashboard showing total members, active memberships, today's
classes and monthly income. Full Django admin support included.

## Features

- **Membership Plans:** name, duration in months and fee; a plan with
  memberships cannot be deleted; a negative fee is rejected, and a fee
  of ৳0.00 means a free plan
- **Trainers:** name, phone, email and specialization; detail page
  lists the classes they run
- **Members:** name, phone, email, date of birth, gender and address;
  detail page shows their memberships, class bookings and payments,
  plus total paid
- **Memberships:** member, plan, start and end dates, status (Active /
  Expired / Cancelled); the end date is auto-calculated from the plan
  duration when left blank; a member cannot hold two overlapping
  memberships; fee, amount paid and balance due are tracked, and a
  membership can be renewed (a new one starts the day after the old
  one ends), cancelled or marked expired
- **Classes:** name, trainer, day of the week, start and end time and
  capacity; a trainer cannot run two overlapping classes on the same
  day; booked count, spots left and full status are shown
- **Class Bookings:** member, class, booked date and status (Booked /
  Cancelled / Attended); a member needs an active membership to book,
  cannot book the same class twice, and cannot book a full class;
  bookings can be cancelled or marked attended
- **Payments:** membership, amount, date, method (Cash / bKash / Card /
  Bank Transfer) and status (Paid / Pending / Failed); partial payments
  are allowed, but total paid can never exceed the membership fee;
  a pending payment can be marked paid
- **Dashboard:** total members, active memberships, trainers, plans and
  classes, classes today, income this month and total income,
  memberships expiring in the next 7 days, recent payments and recent
  members
- **Search & filters:** members by name, email or phone and by
  membership status; trainers by name, specialization or email;
  memberships by status or plan; classes by name, trainer or day;
  bookings by status or class; payments by status or method
- **CRUD:** full add, edit, view and delete for plans, trainers,
  members, memberships, classes, bookings and payments
- Django admin with search, filters, date hierarchy, and membership,
  booking and payment inlines

## How to run

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows PowerShell

# 2. Install dependencies
pip install -r requirements.txt

# 3. Apply migrations
python manage.py migrate

# 4. (Optional) Create an admin user
python manage.py createsuperuser

# 5. Start the development server
python manage.py runserver
```

Then open http://127.0.0.1:8000/ for the dashboard and
http://127.0.0.1:8000/admin/ for the Django admin.

## Project structure

```
gym-management-system/
├── gym_management_project/    # Django project settings and URLs
├── gym/                       # App: models, views, forms, admin, tests
│   ├── templates/gym/         # Dashboard, member, trainer, plan,
│   │                          # membership, class, booking and payment pages
│   └── migrations/
├── manage.py
├── requirements.txt
└── README.md
```

## Running the tests

```bash
python manage.py test
```
