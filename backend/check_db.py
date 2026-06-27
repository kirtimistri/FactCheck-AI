import sqlite3
conn = sqlite3.connect('factchecker.db')
cursor = conn.cursor()

# Get all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()
print("Tables:")
for table in tables:
    print(table[0])

# Get schema for analysis_sessions table
cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='analysis_sessions'")
schema = cursor.fetchone()
if schema:
    print("Table schema:", schema[0])
else:
    print("Table analysis_sessions does not exist")

# Get column info for analysis_sessions
cursor.execute("PRAGMA table_info(analysis_sessions)")
columns = cursor.fetchall()
print("\nColumns:")
for col in columns:
    print(col)

conn.close()