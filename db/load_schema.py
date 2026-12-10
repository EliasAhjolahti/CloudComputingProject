import os
from pathlib import Path
from dotenv import load_dotenv
import pymysql

# Etsii projektin juurikansion ja lataa .env-tiedoston, jos sellainen löytyy
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / "api" / ".env")

SCHEMA_FILE = BASE_DIR / "db" / "schema.sql"


def get_connection():
    return pymysql.connect(
        host=os.getenv("DB_HOST", "10.0.3.118"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        charset="utf8mb4",
    )


def main():
    sql = SCHEMA_FILE.read_text(encoding="utf-8")

    # Jaetaan SQL-lauseet puolipisteestä, jotta ne ajetaan yksi kerrallaan
    statements = [s.strip() for s in sql.split(";") if s.strip()]

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            for statement in statements:
                cursor.execute(statement)
        conn.commit()
        print("Tietokanta ja esimerkkidata ladattu onnistuneesti.")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()