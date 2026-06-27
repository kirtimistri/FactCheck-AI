"""Initialize PostgreSQL tables for Fact Checker AI."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import init_db, check_db_connection, DATABASE_URL

if __name__ == "__main__":
    print(f"Database URL: {DATABASE_URL.split('@')[-1] if '@' in DATABASE_URL else DATABASE_URL}")
    if not check_db_connection():
        print("ERROR: Cannot connect to PostgreSQL.")
        print("Start database: docker compose up -d")
        raise SystemExit(1)
    init_db()
    print("PostgreSQL tables created successfully.")
