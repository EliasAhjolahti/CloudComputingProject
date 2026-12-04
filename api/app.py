from datetime import date, datetime

from flask import Flask, abort, jsonify, request
from flask.json.provider import DefaultJSONProvider

from db import get_connection


class JSONProvider(DefaultJSONProvider):
    """Return dates as ISO 8601 (2026-11-20T17:30:00) instead of Flask's
    default HTTP date format."""

    ensure_ascii = False

    @staticmethod
    def default(o):
        if isinstance(o, (date, datetime)):
            return o.isoformat()
        return DefaultJSONProvider.default(o)


app = Flask(__name__)
app.json = JSONProvider(app)

CUSTOMER_COLUMNS = "customer_id, organisation_name, support_email, site"
LAPTOP_COLUMNS = (
    "device_id, customer_id, manufacturer, model, serial_number, "
    "operating_system, site, status"
)
# `active` is true when today falls within the agreement's validity period.
AGREEMENT_COLUMNS = (
    "agreement_id, customer_id, title, support_plan, valid_from, valid_until, "
    "(CURDATE() BETWEEN valid_from AND valid_until) AS active"
)
TICKET_COLUMNS = (
    "ticket_id, customer_id, device_id, opened_at, title, description, "
    "status, resolution"
)


def query_all(sql, params=()):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def query_one(sql, params=()):
    rows = query_all(sql, params)
    return rows[0] if rows else None


def get_laptop_or_404(device_id):
    laptop = query_one(
        f"SELECT {LAPTOP_COLUMNS} FROM laptops WHERE device_id = %s", (device_id,)
    )
    if laptop is None:
        abort(404, description=f"Kannettavaa {device_id} ei löydy")
    return laptop


def bool_active(agreements):
    """MariaDB returns the `active` comparison as 0/1; turn it into true/false."""
    for agreement in agreements:
        agreement["active"] = bool(agreement["active"])
    return agreements


@app.errorhandler(404)
def not_found(error):
    return jsonify(error=error.description), 404


@app.get("/api/health")
def health():
    return jsonify(status="ok")


@app.get("/api/customers")
def search_customers():
    """Search customers by name or ID. Without q, returns all customers."""
    q = request.args.get("q", "").strip()
    pattern = f"%{q}%"
    customers = query_all(
        f"""
        SELECT {CUSTOMER_COLUMNS}
        FROM customers
        WHERE customer_id LIKE %s OR organisation_name LIKE %s
        ORDER BY organisation_name
        LIMIT 50
        """,
        (pattern, pattern),
    )
    return jsonify(customers)


@app.get("/api/customers/<customer_id>")
def get_customer(customer_id):
    """One customer with their laptops, agreements and tickets."""
    customer = query_one(
        f"SELECT {CUSTOMER_COLUMNS} FROM customers WHERE customer_id = %s",
        (customer_id,),
    )
    if customer is None:
        abort(404, description=f"Asiakasta {customer_id} ei löydy")

    customer["laptops"] = query_all(
        f"SELECT {LAPTOP_COLUMNS} FROM laptops WHERE customer_id = %s ORDER BY device_id",
        (customer_id,),
    )
    customer["agreements"] = bool_active(
        query_all(
            f"SELECT {AGREEMENT_COLUMNS} FROM agreements WHERE customer_id = %s "
            "ORDER BY valid_from",
            (customer_id,),
        )
    )
    customer["tickets"] = query_all(
        f"SELECT {TICKET_COLUMNS} FROM tickets WHERE customer_id = %s "
        "ORDER BY opened_at DESC",
        (customer_id,),
    )
    return jsonify(customer)


@app.get("/api/laptops/<device_id>")
def get_laptop(device_id):
    """One laptop and the customer who owns it."""
    laptop = get_laptop_or_404(device_id)
    laptop["owner"] = query_one(
        f"SELECT {CUSTOMER_COLUMNS} FROM customers WHERE customer_id = %s",
        (laptop["customer_id"],),
    )
    return jsonify(laptop)


@app.get("/api/laptops/<device_id>/tickets")
def get_laptop_tickets(device_id):
    """Tickets for one laptop, newest first."""
    get_laptop_or_404(device_id)
    tickets = query_all(
        f"SELECT {TICKET_COLUMNS} FROM tickets WHERE device_id = %s "
        "ORDER BY opened_at DESC",
        (device_id,),
    )
    return jsonify(tickets)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
