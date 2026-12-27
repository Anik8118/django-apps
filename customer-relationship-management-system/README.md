# Customer Relationship Management System — Django App

A complete Django customer relationship management system.
Track customers, their contacts, sales deals and every
interaction — with a dashboard showing total customers,
open deals, pipeline value, won value and overdue
follow-ups. Full Django admin support included.

## Features

- **Customers:** name, company, email, phone, address,
  status (Lead / Prospect / Customer / Inactive) and source
  (Website / Referral / Social Media / Cold Call / Walk-in /
  Other); one customer per email address — duplicates are
  blocked
- **Contacts:** one person at a customer, with role, email
  and phone; the same email can belong to different
  customers, but not twice to the same customer
- **Deals:** title, customer, value in BDT, stage (Lead /
  Qualified / Proposal / Negotiation / Won / Lost),
  probability (0–100%), expected close date and closed date;
  one-click "Mark as Won" / "Mark as Lost" from the deal
  page, with the weighted expected value shown
- **Interactions:** calls, emails, meetings and notes with a
  customer, optionally tied to a deal, with a follow-up
  date; a dedicated follow-ups page lists overdue, due
  today and upcoming follow-ups
- **Business rules (enforced in code and covered by tests):**
  no duplicate customer email; no duplicate contact email
  per customer; a closed deal (Won or Lost) cannot be
  edited, re-opened or deleted; an open deal's expected
  close date cannot be in the past; deal value cannot be
  negative and probability must be 0–100; an interaction
  cannot be dated in the future and its follow-up date
  cannot be in the past; a customer with deals cannot be
  deleted
- **Dashboard:** total customers, leads, prospects, active
  customers, contacts, total / open / won / lost deals,
  pipeline value, won value, total interactions,
  interactions today, overdue follow-ups, follow-ups today,
  deals by stage, overdue follow-ups, recent deals,
  recent customers and recent interactions
- **Search & filters:** customers by keyword, status and
  source; contacts by keyword and customer; deals by
  keyword, stage and customer; interactions by keyword,
  type and customer
- **CRUD:** full add, edit, view and delete for customers,
  contacts, deals and interactions, plus add-contact,
  add-deal and log-interaction straight from a customer's
  page
- Django admin with search, filters, date hierarchy, and
  contact, deal and interaction inlines on customers plus
  interaction inlines on deals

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
customer-relationship-management-system/
├── crm_project/               # Django project settings and URLs
├── crm/                       # App: models, views, forms, admin, tests
│   ├── templates/crm/         # Dashboard, customer, contact, deal
│   │                          # and interaction pages
│   └── migrations/
├── manage.py
├── requirements.txt
└── README.md
```

## Running the tests

```bash
python manage.py test
```
