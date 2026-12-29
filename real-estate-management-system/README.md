# Real Estate Management System — Django App

A complete Django real estate management system. List
properties for sale or rent across Dhaka, register agents
and clients, take inquiries, book site visits and close
deals — with a dashboard showing total and available
properties, total agents and clients, upcoming site visits
and total deal value. Full Django admin support included.

## Features

- **Properties:** title, type (Flat / Apartment / House /
  Plot / Land / Commercial / Shop / Office), purpose (Sale /
  Rent), price in BDT, area in sqft, bedrooms, bathrooms,
  location / area (Dhanmondi, Uttara, Mirpur, Bashundhara
  R/A and more), address, status (Available / Booked / Sold
  / Rented) and listing agent
- **Agents:** name, email, phone, agency, commission rate
  (0–100%) and active status; one agent per email address
  — duplicates are blocked
- **Clients:** name, email, phone, type (Buyer / Renter /
  Investor), budget in BDT and preferred area
- **Inquiries:** property, client (optional), name, email,
  phone, message and status (New / Contacted / Visited /
  Closed); the same email + phone cannot enquire twice
  about the same property
- **Site visits:** property, client, agent, date and time,
  status (Scheduled / Completed / Cancelled / No Show) and
  notes; one-click "Mark Completed" / "Cancel" from the
  visit page
- **Deals:** property, client, agent, agreed price in BDT,
  commission, deal date, status (Pending / Completed /
  Cancelled) and notes; one-click "Mark Completed" /
  "Cancel" from the deal page — completing a deal marks
  the property Sold (sale) or Rented (rent)
- **Business rules (enforced in code and covered by tests):**
  price and area must be positive; bedrooms and bathrooms
  cannot be negative; a Sold or Rented property cannot be
  booked for a new site visit or a new deal; a site visit
  cannot be booked in the past; the same property cannot
  be double-booked for a visit at the same time (cancelling
  a visit frees the slot); a duplicate inquiry from the
  same email + phone for the same property is blocked;
  agent commission must be 0–100%; a client budget cannot
  be negative; an agent with properties, visits or deals
  cannot be deleted
- **Dashboard:** total properties, available / booked /
  sold / rented properties, total and active agents, total
  clients, total and upcoming site visits, visits today,
  total and new inquiries, total / completed / pending
  deals, total deal value, properties by type and status,
  deals by status, upcoming site visits, recently listed
  properties, recent inquiries and recent deals
- **Search & filters:** properties by keyword, type,
  purpose and status; agents by keyword; clients by
  keyword and type; inquiries by keyword, status and
  property; site visits and deals by keyword and status
- **CRUD:** full add, edit, view and delete for properties,
  agents, clients, inquiries, site visits and deals, plus
  booking a visit, adding an inquiry or creating a deal
  straight from a property's or a client's page, and
  listing a property straight from an agent's page
- Django admin with search, filters, date hierarchy, and
  inquiry, site visit and deal inlines on properties,
  clients and agents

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
real-estate-management-system/
├── real_estate_project/       # Django project settings and URLs
├── realestate/                # App: models, views, forms, admin, tests
│   ├── templates/realestate/  # Dashboard, property, agent, client,
│   │                          # inquiry, site visit and deal pages
│   └── migrations/
├── manage.py
├── requirements.txt
└── README.md
```

## Running the tests

```bash
python manage.py test
```
