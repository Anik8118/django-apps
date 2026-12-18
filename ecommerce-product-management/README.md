# E-commerce Product Management — Django App

A complete Django e-commerce product management system. Manage
product categories, products with stock, customers and orders — with
the dashboard showing total revenue, low-stock alerts and recent
orders. Full Django admin support included.

## Features

- **Categories:** name and description; a category cannot be
  deleted while it still has products (protected delete)
- **Products:** name, category, unique SKU, price, stock quantity,
  description, image URL and an active flag; price and stock can
  never be negative, and inactive products cannot be picked for
  new orders
- **Customers:** name, unique email, phone and address, with order
  count and total spent (cancelled orders excluded)
- **Orders:** customer, status (pending / processing / shipped /
  delivered / cancelled), notes and order items; the order total
  is the sum of the item subtotals, and the unit price is captured
  at order time (or filled in from the product's current price)
- **Stock protection:** placing an order reduces stock, and an
  order cannot be placed for more than the available stock —
  checked both when the form is validated and again under a row
  lock when the item is saved, so two items in one order cannot
  oversell together either; editing an item's quantity adjusts
  stock by the difference, and deleting an item returns its
  quantity to stock
- **Cancelling:** only pending or processing orders can be
  cancelled; cancelling returns the items to stock, and a
  cancelled order cannot be reopened; deleting an order also
  returns its items to stock
- **Dashboard:** total revenue (cancelled orders excluded), total
  products, categories, customers and orders, pending orders,
  low-stock and out-of-stock counts, a low-stock alert table,
  recent orders and per-category product and order counts
- **Search & filters:** products by name or SKU, filter by
  category, stock level (in / low / out) or active flag; customers
  by name, email or phone; orders by status, customer or date
- **CRUD:** full add, edit, view and delete for categories,
  products, customers and orders; product and customer detail
  pages list their orders
- Django admin with search, filters, date hierarchy and inlines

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
ecommerce-product-management/
├── manage.py
├── requirements.txt
├── ecommerce_management_project/  # project settings and URLs
│   ├── settings.py
│   └── urls.py
└── store/                         # the store app
    ├── models.py                  # Category, Product, Customer, Order, OrderItem
    ├── views.py                   # dashboard / category / product / customer / order views
    ├── forms.py                   # ModelForms for all models + order item formset
    ├── urls.py
    ├── admin.py
    └── templates/store/           # dashboard, list, detail and form pages
```

## Tests / checks

```bash
python manage.py check
python -m py_compile manage.py ecommerce_management_project/*.py store/*.py
python manage.py test
```
