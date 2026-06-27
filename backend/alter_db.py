import sqlite3
conn = sqlite3.connect('factchecker.db')
cursor = conn.cursor()

# Add missing columns to analysis_sessions table
try:
    cursor.execute("ALTER TABLE analysis_sessions ADD COLUMN conclusion TEXT")
    print("Added conclusion column")
except Exception as e:
    print(f"Error adding conclusion column: {e}")

try:
    cursor.execute("ALTER TABLE analysis_sessions ADD COLUMN video_title TEXT")
    print("Added video_title column")
except Exception as e:
    print(f"Error adding video_title column: {e}")

try:
    cursor.execute("ALTER TABLE analysis_sessions ADD COLUMN processing_steps JSON")
    print("Added processing_steps column")
except Exception as e:
    print(f"Error adding processing_steps column: {e}")

try:
    cursor.execute("ALTER TABLE analysis_sessions ADD COLUMN full_result JSON")
    print("Added full_result column")
except Exception as e:
    print(f"Error adding full_result column: {e}")

conn.commit()
conn.close()
print("Done!")