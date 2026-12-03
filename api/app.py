from flask import Flask, jsonify, request

from db import get_connection

app = Flask(__name__)
app.json.ensure_ascii = False


@app.get("/api/health")
def health():
    return jsonify(status="ok")


@app.get("/api/customers")
def search_customers():
    """Search customers by name or ID. Without q, returns all customers."""
    q = request.args.get("q", "").strip()
    pattern = f"%{q}%"

    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT customer_id, organisation_name, support_email, site
            FROM customers
            WHERE customer_id LIKE %s OR organisation_name LIKE %s
            ORDER BY organisation_name
            LIMIT 50
            """,
            (pattern, pattern),
        )
        customers = cur.fetchall()

    return jsonify(customers)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
