"""Import support agreements and Markdown guides into the database.

    python scripts/import_content.py            # import
    python scripts/import_content.py --dry-run  # only check the files

Sources:
- data/agreements/agreements.csv: one row per agreement. Each pdf_path must
  point to an existing PDF under data/ (e.g. agreements/agr-001-2026.pdf).
- data/guides/*.md: one guide per file. The file name without ".md" is the
  guide's slug, and the "title" in the front matter is its title.

Safe to run again: existing rows are updated, nothing is duplicated.
Rows that are not in the files are left as they are.

Uses the same database settings as the API (api/.env). Needs the columns
from db/migrations/001_loan_laptop_and_guide_slug.sql.
"""

import csv
import os
import sys
from pathlib import Path

import pymysql
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
AGREEMENTS_CSV = DATA_DIR / "agreements" / "agreements.csv"
GUIDES_DIR = DATA_DIR / "guides"


def read_agreements():
    """Rows from agreements.csv, checked. Raises ValueError on a problem."""
    with AGREEMENTS_CSV.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        if row["loan_laptop"] not in ("0", "1"):
            raise ValueError(f"{row['agreement_id']}: loan_laptop must be 0 or 1")
        if not (DATA_DIR / row["pdf_path"]).is_file():
            raise ValueError(f"{row['agreement_id']}: PDF not found: data/{row['pdf_path']}")
        row["loan_laptop"] = row["loan_laptop"] == "1"
    return rows


def parse_guide(path):
    """Split a Markdown file into (front matter dict, body).

    The front matter is the block between the first two "---" lines, with
    simple "key: value" lines. The body is stored in the database.
    """
    text = path.read_text(encoding="utf-8")
    meta = {}
    if text.startswith("---\n"):
        header, _, text = text[4:].partition("\n---\n")
        for line in header.splitlines():
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip().strip('"')
    if not meta.get("title"):
        raise ValueError(f"{path.name}: front matter has no title")
    return meta, text.strip() + "\n"


def read_guides():
    """(slug, title, content_md) for every published guide in data/guides/."""
    guides = []
    for path in sorted(GUIDES_DIR.glob("*.md")):
        meta, body = parse_guide(path)
        if meta.get("status", "published") != "published":
            continue  # drafts and archived versions are not imported
        guides.append((path.stem, meta["title"], body))
    return guides


def connect():
    load_dotenv(ROOT / "api" / ".env")
    return pymysql.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ.get("DB_PORT", "3306")),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        charset="utf8mb4",
    )


def import_all(conn, agreements, guides):
    with conn.cursor() as cur:
        for a in agreements:
            # Insert a new agreement, or update all fields of an existing one.
            cur.execute(
                """
                INSERT INTO agreements (agreement_id, customer_id, title, support_plan,
                                        valid_from, valid_until, loan_laptop, pdf_path)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    customer_id = VALUES(customer_id), title = VALUES(title),
                    support_plan = VALUES(support_plan), valid_from = VALUES(valid_from),
                    valid_until = VALUES(valid_until), loan_laptop = VALUES(loan_laptop),
                    pdf_path = VALUES(pdf_path)
                """,
                (a["agreement_id"], a["customer_id"], a["title"], a["support_plan"],
                 a["valid_from"], a["valid_until"], a["loan_laptop"], a["pdf_path"]),
            )
        for slug, title, content in guides:
            # slug is UNIQUE, so the same file always updates the same row.
            cur.execute(
                """
                INSERT INTO guides (slug, title, content_md) VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE title = VALUES(title), content_md = VALUES(content_md)
                """,
                (slug, title, content),
            )
    conn.commit()


def main():
    try:
        agreements = read_agreements()
        guides = read_guides()
    except ValueError as e:
        sys.exit(f"Virhe tiedostoissa: {e}")

    print(f"Sopimuksia: {len(agreements)}, ohjeita: {len(guides)}")
    for slug, title, _ in guides:
        print(f"  {slug}: {title}")
    if "--dry-run" in sys.argv:
        print("Kuivaharjoitus: tietokantaan ei kirjoitettu.")
        return

    conn = connect()
    try:
        import_all(conn, agreements, guides)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    print("Tuonti valmis.")


if __name__ == "__main__":
    main()
