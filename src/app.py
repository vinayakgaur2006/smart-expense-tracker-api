"""
Smart Expense Tracker API

Endpoints:
    POST   /expenses                    - Add a new expense
    GET    /expenses                    - View all expenses (optional ?category=)
    GET    /expenses/<id>                - View a single expense
    PUT/PATCH /expenses/<id>             - Update an expense (partial updates allowed)
    DELETE /expenses/<id>                - Delete an expense
    GET    /expenses/total               - Total expenses (optional ?category=)
    GET    /expenses/total/by-category   - Totals broken down by every category
    GET    /expenses/summary/monthly     - Bonus: totals broken down by month (YYYY-MM)
"""

from flask import Flask, request, jsonify
from datetime import datetime
import uuid


def validate_expense_payload(data, partial=False):
    """
    Validates the incoming JSON body for creating/updating an expense.
    Returns (cleaned_data, error_message). error_message is None if valid.
    """
    if not isinstance(data, dict):
        return None, "Request body must be a JSON object."

    required_fields = ["title", "amount", "category", "date"]
    if not partial:
        missing = [f for f in required_fields if f not in data]
        if missing:
            return None, f"Missing required field(s): {', '.join(missing)}"

    cleaned = {}

    if "title" in data:
        title = data["title"]
        if not isinstance(title, str) or not title.strip():
            return None, "Field 'title' must be a non-empty string."
        cleaned["title"] = title.strip()

    if "amount" in data:
        amount = data["amount"]
        if isinstance(amount, bool) or not isinstance(amount, (int, float)):
            return None, "Field 'amount' must be a number."
        if amount <= 0:
            return None, "Field 'amount' must be greater than 0."
        cleaned["amount"] = round(float(amount), 2)

    if "category" in data:
        category = data["category"]
        if not isinstance(category, str) or not category.strip():
            return None, "Field 'category' must be a non-empty string."
        cleaned["category"] = category.strip().lower()

    if "date" in data:
        date_str = data["date"]
        if not isinstance(date_str, str):
            return None, "Field 'date' must be a string in YYYY-MM-DD format."
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            return None, "Field 'date' must be in YYYY-MM-DD format."
        cleaned["date"] = date_str

    return cleaned, None


def create_app():
    """Application factory. Each app instance gets its own isolated store,
    which keeps tests from leaking state into one another."""
    app = Flask(__name__)

    # In-memory "database". Swap this out for a real DB (SQLite/Postgres/etc.)
    # in production -- data here is lost when the process restarts.
    app.config["EXPENSES"] = {}

    @app.route("/expenses", methods=["POST"])
    def add_expense():
        data = request.get_json(silent=True)
        if data is None:
            return jsonify({"error": "Request body must be valid JSON."}), 400

        cleaned, error = validate_expense_payload(data, partial=False)
        if error:
            return jsonify({"error": error}), 400

        expense_id = str(uuid.uuid4())
        expense = {
            "id": expense_id,
            "title": cleaned["title"],
            "amount": cleaned["amount"],
            "category": cleaned["category"],
            "date": cleaned["date"],
        }
        app.config["EXPENSES"][expense_id] = expense

        return jsonify(expense), 201

    @app.route("/expenses", methods=["GET"])
    def get_expenses():
        category = request.args.get("category")

        results = list(app.config["EXPENSES"].values())
        if category:
            category = category.strip().lower()
            results = [e for e in results if e["category"] == category]

        results.sort(key=lambda e: e["date"], reverse=True)

        return jsonify({"count": len(results), "expenses": results}), 200

    @app.route("/expenses/total", methods=["GET"])
    def get_total():
        category = request.args.get("category")

        results = list(app.config["EXPENSES"].values())
        if category:
            category = category.strip().lower()
            results = [e for e in results if e["category"] == category]

        total = round(sum(e["amount"] for e in results), 2)

        response = {"total": total, "count": len(results)}
        if category:
            response["category"] = category
        return jsonify(response), 200

    @app.route("/expenses/total/by-category", methods=["GET"])
    def get_total_by_category():
        expenses = app.config["EXPENSES"].values()
        totals = {}
        counts = {}
        for e in expenses:
            totals[e["category"]] = totals.get(e["category"], 0) + e["amount"]
            counts[e["category"]] = counts.get(e["category"], 0) + 1

        breakdown = [
            {"category": cat, "total": round(amount, 2), "count": counts[cat]}
            for cat, amount in sorted(totals.items(), key=lambda x: -x[1])
        ]

        grand_total = round(sum(totals.values()), 2)

        return jsonify({"grand_total": grand_total, "by_category": breakdown}), 200

    @app.route("/expenses/summary/monthly", methods=["GET"])
    def get_monthly_summary():
        """Bonus feature: totals broken down by calendar month (YYYY-MM)."""
        expenses = app.config["EXPENSES"].values()
        totals = {}
        counts = {}
        for e in expenses:
            month_key = e["date"][:7]  # "YYYY-MM-DD" -> "YYYY-MM"
            totals[month_key] = totals.get(month_key, 0) + e["amount"]
            counts[month_key] = counts.get(month_key, 0) + 1

        breakdown = [
            {"month": month, "total": round(amount, 2), "count": counts[month]}
            for month, amount in sorted(totals.items())
        ]

        grand_total = round(sum(totals.values()), 2)

        return jsonify({"grand_total": grand_total, "by_month": breakdown}), 200

    @app.route("/expenses/<expense_id>", methods=["GET"])
    def get_expense(expense_id):
        expense = app.config["EXPENSES"].get(expense_id)
        if expense is None:
            return jsonify({"error": f"Expense with id '{expense_id}' not found."}), 404
        return jsonify(expense), 200

    @app.route("/expenses/<expense_id>", methods=["PUT", "PATCH"])
    def update_expense(expense_id):
        expense = app.config["EXPENSES"].get(expense_id)
        if expense is None:
            return jsonify({"error": f"Expense with id '{expense_id}' not found."}), 404

        data = request.get_json(silent=True)
        if data is None:
            return jsonify({"error": "Request body must be valid JSON."}), 400

        cleaned, error = validate_expense_payload(data, partial=True)
        if error:
            return jsonify({"error": error}), 400

        expense.update(cleaned)
        return jsonify(expense), 200

    @app.route("/expenses/<expense_id>", methods=["DELETE"])
    def delete_expense(expense_id):
        expenses = app.config["EXPENSES"]
        if expense_id not in expenses:
            return jsonify({"error": f"Expense with id '{expense_id}' not found."}), 404

        deleted = expenses.pop(expense_id)
        return jsonify({"message": "Expense deleted successfully.", "expense": deleted}), 200

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Resource not found."}), 404

    @app.errorhandler(405)
    def method_not_allowed(e):
        return jsonify({"error": "Method not allowed on this endpoint."}), 405

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, host="0.0.0.0", port=5000)
