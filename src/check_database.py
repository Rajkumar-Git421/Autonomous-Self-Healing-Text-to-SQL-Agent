
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "company_sales.db"

connection = sqlite3.connect(DB_PATH)
cursor = connection.cursor()

# Display all database tables
cursor.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
    ORDER BY name
""")

tables = cursor.fetchall()

print("Tables available in database:")

for table in tables:
    print("-", table[0])

# Display the number of records in each table
for table_name, in tables:
    cursor.execute(f"SELECT COUNT(*) FROM [{table_name}]")
    count = cursor.fetchone()[0]
    print(f"{table_name}: {count} records")

connection.close()