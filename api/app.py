import os
from datetime import date, datetime
from pathlib import Path

from flask import Flask, abort, jsonify, request, send_from_directory
from flask.json.provider import DefaultJSONProvider
from werkzeug.security import safe_join

from db import get_connection

# Agreement PDFs live in the repo's data/ folder. agreements.pdf_path is
# relative to it, e.g. "agreements/agr-001-2026.pdf".
DATA_DIR = Path(os.environ.get("DATA_DIR", Path(__file__).resolve().parent.parent / "data"))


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
# `loan_laptop` tells whether the agreement includes a loan laptop.
AGREEMENT_COLUMNS = (
    "agreement_id, customer_id, title, support_plan, valid_from, valid_until, "
    "loan_laptop, (CURDATE() BETWEEN valid_from AND valid_until) AS active"
)
TICKET_COLUMNS = (
    "ticket_id, customer_id, device_id, opened_at, title, description, "
    "status, resolution"
)
GUIDE_SUMMARY_COLUMNS = "guide_id, title, updated_at"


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


def bool_flags(agreements):
    """MariaDB returns `active` and `loan_laptop` as 0/1; turn them into true/false."""
    for agreement in agreements:
        agreement["active"] = bool(agreement["active"])
        agreement["loan_laptop"] = bool(agreement["loan_laptop"])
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
    customer["agreements"] = bool_flags(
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


@app.get("/api/agreements/<agreement_id>/pdf")
def get_agreement_pdf(agreement_id):
    """The agreement's PDF file, shown inline in the browser or app."""
    agreement = query_one(
        "SELECT pdf_path FROM agreements WHERE agreement_id = %s", (agreement_id,)
    )
    if agreement is None:
        abort(404, description=f"Sopimusta {agreement_id} ei löydy")

    # safe_join returns None if pdf_path tries to escape DATA_DIR (e.g. "../").
    path = safe_join(str(DATA_DIR), agreement["pdf_path"])
    if path is None or not os.path.isfile(path):
        abort(404, description=f"Sopimuksen {agreement_id} PDF-tiedostoa ei löydy")

    return send_from_directory(
        DATA_DIR,
        agreement["pdf_path"],
        mimetype="application/pdf",
        download_name=f"{agreement_id}.pdf",
    )


@app.get("/api/guides")
def search_guides():
    """Search guides by title or content. Without q, returns all guides.
    The list has no content; fetch one guide for its Markdown."""
    # A hyphen and a space match each other: "after hours" finds "After-hours".
    q = request.args.get("q", "").strip().replace("-", " ")
    pattern = f"%{q}%"
    guides = query_all(
        f"""
        SELECT {GUIDE_SUMMARY_COLUMNS}
        FROM guides
        WHERE REPLACE(title, '-', ' ') LIKE %s
           OR REPLACE(content_md, '-', ' ') LIKE %s
        ORDER BY title
        LIMIT 50
        """,
        (pattern, pattern),
    )
    return jsonify(guides)


def get_guide_or_404(column, value):
    # column is one of our own two names below, never user input.
    guide = query_one(
        f"SELECT {GUIDE_SUMMARY_COLUMNS}, content_md FROM guides WHERE {column} = %s",
        (value,),
    )
    if guide is None:
        abort(404, description=f"Ohjetta {value} ei löydy")
    return guide


@app.get("/api/guides/<int:guide_id>")
def get_guide(guide_id):
    """One guide with its current Markdown content."""
    return jsonify(get_guide_or_404("guide_id", guide_id))


@app.get("/api/guides/<slug>")
def get_guide_by_slug(slug):
    """Same as above by slug, e.g. loan-device-policy. Guides link to each
    other with it: [Loan device policy](loan-device-policy.md)."""
    return jsonify(get_guide_or_404("slug", slug))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
