"""
Migration: Add subject column to users table.
Run once to upgrade existing database.
"""
import sqlite3
from pathlib import Path

db_path = Path(__file__).parent / 'data' / 'database' / 'attendance.db'

if not db_path.exists():
    print(f"Database not found at {db_path}")
    print("It will be created with the correct schema on first app startup.")
else:
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    cur.execute("PRAGMA table_info(users)")
    cols = [row[1] for row in cur.fetchall()]
    print(f"Existing columns in users table: {cols}")
    if 'subject' not in cols:
        cur.execute("ALTER TABLE users ADD COLUMN subject VARCHAR(100)")
        conn.commit()
        print("SUCCESS: Added 'subject' column to users table.")
    else:
        print("'subject' column already exists. No migration needed.")
    conn.close()
