
import sqlite3
from pathlib import Path

DB_PATH = Path("ecowatch.db")

if not DB_PATH.exists():
    print("ERROR: ecowatch.db not found!")
    raise SystemExit

# Open the existing database in read-only mode
connection = sqlite3.connect(
    f"file:{DB_PATH.resolve().as_posix()}?mode=ro",
    uri=True
)

cursor = connection.cursor()

# Find all database tables
cursor.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type='table'
    AND name NOT LIKE 'sqlite_%'
""")

tables = cursor.fetchall()

print("\n===== ECOWATCH DATABASE =====")

for (table_name,) in tables:
    print(f"\nTABLE: {table_name}")

    cursor.execute(f'PRAGMA table_info("{table_name}")')
    columns = cursor.fetchall()

    print("COLUMNS:")
    for column in columns:
        print(f"  {column[1]} ({column[2]})")

    cursor.execute(f'SELECT * FROM "{table_name}" LIMIT 3')
    rows = cursor.fetchall()

    print("SAMPLE RECORDS:")
    for row in rows:
        print(row)

connection.close()

print("\nDatabase inspection complete!")