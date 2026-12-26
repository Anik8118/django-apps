# Event Management System — Django App

A complete Django event management system. Create events with
a category, organizer, venue, date and time, capacity and
ticket price, and take registrations from attendees — with a
dashboard showing total events, upcoming events, total
registrations and total revenue. Full Django admin support
included.

## Features

- **Categories:** event categories such as Conference,
  Concert or Workshop; a category with events cannot be
  deleted
- **Organizers:** organizer name, email, phone and
  organization; an organizer with events cannot be deleted
- **Events:** title, description, category, organizer, venue,
  start and end date-time, capacity, ticket price in BDT
  (0 = free event), and status (Upcoming / Ongoing /
  Completed / Cancelled); end time must be after start time
- **Registrations:** attendee name, email, phone, number of
  tickets, total price and status (Confirmed / Cancelled);
  register straight from an event's detail page
- **Business rules (enforced in code and covered by tests):**
  registration is blocked beyond the event's capacity,
  for past events and for cancelled or completed events,
  and one email address cannot register twice for the same
  event; cancelling a registration frees its seats, and the
  same email can register again afterwards
- **Dashboard:** total events, upcoming and ongoing events,
  categories, organizers, total registrations, tickets sold,
  total revenue, registrations today, cancelled
  registrations, upcoming events, recent events and recent
  registrations
- **Search & filters:** events by keyword (title, venue or
  description), category, status and organizer;
  registrations by attendee name, email or phone, and by
  event or status; categories and organizers by name
- **CRUD:** full add, edit, view and delete for categories,
  organizers, events and registrations, plus a one-click
  cancel action that frees the seats
- Django admin with search, filters, date hierarchy, and
  event inlines on categories and organizers plus
  registration inlines on events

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
event-management-system/
├── event_management_project/  # Django project settings and URLs
├── events/                    # App: models, views, forms, admin, tests
│   ├── templates/events/      # Dashboard, category, organizer, event
│   │                          # and registration pages
│   └── migrations/
├── manage.py
├── requirements.txt
└── README.md
```

## Running the tests

```bash
python manage.py test
```
