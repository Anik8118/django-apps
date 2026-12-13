# Expense Tracker — Django App

A complete Django expense tracker. Record income and expenses under
categories, watch the dashboard for totals, balance and spending by
category, review any month in the monthly summary, and set a monthly
budget per category with an over-budget warning. Full Django admin
support included.

## Features

- **Categories:** name, income/expense type, optional colour; the same
  name can exist once per type
- **Transactions:** title, amount, income/expense type, category, date,
  payment method (cash / card / bank transfer / mobile banking), notes;
  a category must match the transaction type, and amounts must be
  positive
- **Dashboard:** total income, total expense, balance, this month's
  income and expense, spending and income by category for the month,
  recent transactions, and an over-budget warning
- **Monthly summary:** pick any month (or step to the previous/next
  one) and see income, expense, balance and per-category totals for
  that month
- **Search & filters:** transactions by title or notes; filter by
  category, type or month
- **Budgets:** monthly spending limit per expense category, showing
  spent vs limit, remaining amount, percent used and an over-budget
  flag; the budget month is normalised to the 1st of the month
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
expense-tracker/
├── manage.py
├── requirements.txt
├── expense_tracker_project/  # project settings and URLs
│   ├── settings.py
│   └── urls.py
└── expenses/                 # the expenses app
    ├── models.py             # Category, Transaction, Budget
    ├── views.py              # dashboard / transaction / category /
    │                         # monthly summary / budget views
    ├── forms.py              # ModelForms for transactions, categories,
    │                         # budgets
    ├── urls.py
    ├── admin.py
    └── templates/expenses/   # dashboard, list, detail and form pages
```

## Tests / checks

```bash
python manage.py check
python -m py_compile manage.py expense_tracker_project/*.py expenses/*.py
python manage.py test
```
