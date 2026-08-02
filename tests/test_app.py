"""
Test suite for the Smart Expense Tracker API.

Run with:  pytest
"""

import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
from src.app import create_app


@pytest.fixture
def client():
    """Fresh Flask app + test client for every test, so no state leaks
    between tests."""
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def add_expense(client, title="Groceries", amount=45.50, category="Food", date="2026-07-15"):
    return client.post(
        "/expenses",
        json={"title": title, "amount": amount, "category": category, "date": date},
    )


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------

def test_add_expense_success(client):
    resp = add_expense(client)
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["title"] == "Groceries"
    assert body["amount"] == 45.50
    assert body["category"] == "food"  # normalized to lowercase
    assert body["date"] == "2026-07-15"
    assert "id" in body


def test_add_expense_missing_fields(client):
    resp = client.post("/expenses", json={"title": "Incomplete"})
    assert resp.status_code == 400
    assert "error" in resp.get_json()


def test_add_expense_negative_amount(client):
    resp = add_expense(client, amount=-10)
    assert resp.status_code == 400


def test_add_expense_zero_amount(client):
    resp = add_expense(client, amount=0)
    assert resp.status_code == 400


def test_add_expense_non_numeric_amount(client):
    resp = client.post(
        "/expenses",
        json={"title": "Bad", "amount": "not-a-number", "category": "food", "date": "2026-07-15"},
    )
    assert resp.status_code == 400


def test_add_expense_invalid_date_format(client):
    resp = add_expense(client, date="15-07-2026")
    assert resp.status_code == 400


def test_add_expense_empty_title(client):
    resp = add_expense(client, title="   ")
    assert resp.status_code == 400


def test_add_expense_non_json_body(client):
    resp = client.post("/expenses", data="not json", content_type="text/plain")
    assert resp.status_code == 400


# ---------------------------------------------------------------------------
# Read / list / filter
# ---------------------------------------------------------------------------

def test_get_all_expenses_empty(client):
    resp = client.get("/expenses")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["count"] == 0
    assert body["expenses"] == []


def test_get_all_expenses(client):
    add_expense(client, title="Groceries", category="Food")
    add_expense(client, title="Uber", category="Transport", amount=12.75)

    resp = client.get("/expenses")
    body = resp.get_json()
    assert resp.status_code == 200
    assert body["count"] == 2


def test_filter_by_category(client):
    add_expense(client, title="Groceries", category="Food")
    add_expense(client, title="Coffee", category="Food", amount=4.25)
    add_expense(client, title="Uber", category="Transport", amount=12.75)

    resp = client.get("/expenses?category=food")
    body = resp.get_json()
    assert resp.status_code == 200
    assert body["count"] == 2
    assert all(e["category"] == "food" for e in body["expenses"])


def test_filter_by_category_is_case_insensitive(client):
    add_expense(client, title="Groceries", category="Food")
    resp = client.get("/expenses?category=FOOD")
    assert resp.get_json()["count"] == 1


def test_filter_by_category_no_matches(client):
    add_expense(client, title="Groceries", category="Food")
    resp = client.get("/expenses?category=entertainment")
    body = resp.get_json()
    assert resp.status_code == 200
    assert body["count"] == 0


def test_get_single_expense(client):
    created = add_expense(client).get_json()
    resp = client.get(f"/expenses/{created['id']}")
    assert resp.status_code == 200
    assert resp.get_json()["id"] == created["id"]


def test_get_single_expense_not_found(client):
    resp = client.get("/expenses/does-not-exist")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Update
# ---------------------------------------------------------------------------

def test_update_expense_partial(client):
    created = add_expense(client).get_json()
    resp = client.patch(f"/expenses/{created['id']}", json={"amount": 99.99})
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["amount"] == 99.99
    assert body["title"] == "Groceries"  # untouched


def test_update_expense_not_found(client):
    resp = client.patch("/expenses/does-not-exist", json={"amount": 10})
    assert resp.status_code == 404


def test_update_expense_invalid_value(client):
    created = add_expense(client).get_json()
    resp = client.patch(f"/expenses/{created['id']}", json={"amount": -5})
    assert resp.status_code == 400


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------

def test_delete_expense(client):
    created = add_expense(client).get_json()
    resp = client.delete(f"/expenses/{created['id']}")
    assert resp.status_code == 200

    resp2 = client.get(f"/expenses/{created['id']}")
    assert resp2.status_code == 404


def test_delete_expense_not_found(client):
    resp = client.delete("/expenses/does-not-exist")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Totals
# ---------------------------------------------------------------------------

def test_total_overall(client):
    add_expense(client, amount=45.50, category="Food")
    add_expense(client, amount=12.75, category="Transport")

    resp = client.get("/expenses/total")
    body = resp.get_json()
    assert resp.status_code == 200
    assert body["total"] == 58.25
    assert body["count"] == 2


def test_total_by_single_category(client):
    add_expense(client, amount=45.50, category="Food")
    add_expense(client, amount=4.25, category="Food")
    add_expense(client, amount=12.75, category="Transport")

    resp = client.get("/expenses/total?category=food")
    body = resp.get_json()
    assert body["total"] == 49.75
    assert body["count"] == 2
    assert body["category"] == "food"


def test_total_with_no_expenses(client):
    resp = client.get("/expenses/total")
    body = resp.get_json()
    assert body["total"] == 0
    assert body["count"] == 0


def test_total_by_category_breakdown(client):
    add_expense(client, amount=45.50, category="Food")
    add_expense(client, amount=4.25, category="Food")
    add_expense(client, amount=12.75, category="Transport")

    resp = client.get("/expenses/total/by-category")
    body = resp.get_json()
    assert resp.status_code == 200
    assert body["grand_total"] == 62.50

    by_cat = {row["category"]: row for row in body["by_category"]}
    assert by_cat["food"]["total"] == 49.75
    assert by_cat["food"]["count"] == 2
    assert by_cat["transport"]["total"] == 12.75
    assert by_cat["transport"]["count"] == 1


# ---------------------------------------------------------------------------
# Bonus: monthly summary
# ---------------------------------------------------------------------------

def test_monthly_summary(client):
    add_expense(client, amount=45.50, category="Food", date="2026-07-15")
    add_expense(client, amount=4.25, category="Food", date="2026-07-20")
    add_expense(client, amount=12.75, category="Transport", date="2026-08-01")

    resp = client.get("/expenses/summary/monthly")
    body = resp.get_json()
    assert resp.status_code == 200
    assert body["grand_total"] == 62.50

    by_month = {row["month"]: row for row in body["by_month"]}
    assert by_month["2026-07"]["total"] == 49.75
    assert by_month["2026-07"]["count"] == 2
    assert by_month["2026-08"]["total"] == 12.75
    assert by_month["2026-08"]["count"] == 1


def test_monthly_summary_empty(client):
    resp = client.get("/expenses/summary/monthly")
    body = resp.get_json()
    assert body["grand_total"] == 0
    assert body["by_month"] == []
