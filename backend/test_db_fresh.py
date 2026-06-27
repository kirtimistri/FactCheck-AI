import sys
from pathlib import Path
import os

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.database import init_db, check_db_connection, DATABASE_URL, _build_database_url

print(f"_build_database_url() = {_build_database_url()}")
print(f"DATABASE_URL = {DATABASE_URL}")

if check_db_connection():
    print("SUCCESS: Database connection is working!")
    init_db()
    print("SUCCESS: Database tables initialized!")
else:
    print("ERROR: Cannot connect to database!")
    sys.exit(1)
