import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.database import init_db, check_db_connection, DATABASE_URL

if __name__ == "__main__":
    print(f"Database URL: {DATABASE_URL}")
    if check_db_connection():
        print("SUCCESS: SQLite database connection is working!")
        init_db()
        print("SUCCESS: SQLite database tables initialized!")
    else:
        print("ERROR: Cannot connect to SQLite!")
        sys.exit(1)
