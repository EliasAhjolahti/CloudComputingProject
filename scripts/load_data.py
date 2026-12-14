"""Luo puuttuvat taulut ja lataa data/-kansion tiedostot tietokantaan.

Skriptin voi ajaa monta kertaa: uudet rivit lisätään ja olemassa olevat
päivitetään (INSERT ... ON DUPLICATE KEY UPDATE). Mitään ei poisteta.
"""
import csv
import json
import os
from pathlib import Path

import pymysql
from dotenv import load_dotenv

# Projektin juurikansio (scripts/ on suoraan juuressa)
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / "api" / ".env")

SCHEMA_FILE = BASE_DIR / "db" / "schema.sql"
DATA_DIR = BASE_DIR / "data"
GUIDES_DIR = DATA_DIR / "guides"

# Latausjärjestys viiteavainten mukaan: ensin taulut, joihin muut viittaavat.
# Jokaiselle taululle luetaan data/<taulu>.csv tai data/<taulu>.json.
TABLES = ["customers", "laptops", "agreements", "tickets"]


def get_connection():
    return pymysql.connect(
        host=os.getenv("DB_HOST", "10.0.3.118"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "company_brain"),
        charset="utf8mb4",
    )


def run_schema(cursor):
    """Ajaa db/schema.sql:n lauseet yksi kerrallaan (vain CREATE ... IF NOT EXISTS)."""
    sql = SCHEMA_FILE.read_text(encoding="utf-8")
    for statement in (s.strip() for s in sql.split(";")):
        if statement:
            cursor.execute(statement)


def read_table_file(table):
    """Palauttaa taulun rivit listana sanakirjoja tai None, jos tiedostoa ei ole."""
    csv_path = DATA_DIR / f"{table}.csv"
    json_path = DATA_DIR / f"{table}.json"

    if csv_path.exists():
        with csv_path.open(newline="", encoding="utf-8-sig") as f:
            # Tyhjä CSV-kenttä tarkoittaa NULL-arvoa
            return [
                {key: (value if value != "" else None) for key, value in row.items()}
                for row in csv.DictReader(f)
            ]
    if json_path.exists():
        return json.loads(json_path.read_text(encoding="utf-8"))
    return None


def read_guides():
    """Lukee data/guides/*.md. Otsikko tulee tiedoston alun front matterista:

    ---
    title: Ohjeen otsikko
    ---
    # Markdown-sisältö...
    """
    rows = []
    for path in sorted(GUIDES_DIR.glob("*.md")):
        text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
        if not text.startswith("---\n"):
            raise ValueError(f"{path.name}: alusta puuttuu front matter (---, title: ...)")
        header, separator, body = text[4:].partition("\n---\n")
        if not separator:
            raise ValueError(f"{path.name}: front matterin lopetus (---) puuttuu")
        meta = {}
        for line in header.splitlines():
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
        if not meta.get("title"):
            raise ValueError(f"{path.name}: front matterista puuttuu title")
        rows.append({"title": meta["title"], "content_md": body.strip()})
    return rows


def upsert(cursor, table, rows):
    """Lisää rivit tai päivittää olemassa olevat avaimen perusteella."""
    if not rows:
        return 0

    columns = list(rows[0].keys())
    for number, row in enumerate(rows, start=1):
        if list(row.keys()) != columns:
            raise ValueError(f"{table}: rivin {number} sarakkeet poikkeavat ensimmäisestä")

    col_list = ", ".join(f"`{c}`" for c in columns)
    placeholders = ", ".join(["%s"] * len(columns))
    updates = ", ".join(f"`{c}` = VALUES(`{c}`)" for c in columns)
    sql = (
        f"INSERT INTO `{table}` ({col_list}) VALUES ({placeholders}) "
        f"ON DUPLICATE KEY UPDATE {updates}"
    )
    cursor.executemany(sql, [tuple(row[c] for c in columns) for row in rows])
    return len(rows)


def main():
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            run_schema(cursor)

            for table in TABLES:
                rows = read_table_file(table)
                if rows is None:
                    print(f"{table}: data/{table}.csv tai .json puuttuu, ohitetaan")
                    continue
                print(f"{table}: {upsert(cursor, table, rows)} riviä")

            print(f"guides: {upsert(cursor, 'guides', read_guides())} riviä")

        conn.commit()
        print("Tietokanta ja data ladattu onnistuneesti.")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
