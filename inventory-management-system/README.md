# Inventory Management System — Django App

A complete Django inventory management system. Manage products,
categories and suppliers, track stock in/out with a full movement
history, and get low-stock alerts on the dashboard. Full Django admin
support included.

## Features

- **Products:** unique SKU, name, category, supplier, description,
  unit price, quantity in stock and reorder level; unit price must be
  positive and stock value is calculated automatically
- **Categories:** name and description; a category cannot be deleted
  while it still has products (protected delete)
- **Suppliers:** name, contact person, email, phone and address
- **Stock movements:** stock in, stock out and adjustment records —
  stock out is rejected when it exceeds available stock, and every
  movement updates the product's stock automatically
- **Dashboard:** total products, categories, suppliers, units in stock,
  total stock value, low-stock alerts and recent movements
- **Search & filters:** products by name or SKU; filter by category or
  low-stock only
- **CRUD:** full add, edit, view and delete for products, categories
  and suppliers
- Django admin with search, filters and per-model counts

## How to run

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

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
inventory-management-system/
├── manage.py
├── requirements.txt
├── inventory_management_project/  # project settings and URLs
│   ├── settings.py
│   └── urls.py
└── inventory/                     # the inventory app
    ├── models.py                  # Category, Supplier, Product, StockMovement
    ├── views.py                   # dashboard / product / category / supplier / movement views
    ├── forms.py                   # ModelForms for products, categories, suppliers, movements
    ├── urls.py
    ├── admin.py
    └── templates/inventory/       # dashboard, list, detail and form pages
```

## Tests / checks

```bash
python manage.py check
python -m py_compile manage.py inventory_management_project/*.py inventory/*.py
python manage.py test
```
