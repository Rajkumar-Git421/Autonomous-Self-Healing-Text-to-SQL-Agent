
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "company_sales.db"

connection = sqlite3.connect(DB_PATH)
cursor = connection.cursor()

query = """
SELECT SUM(order_total) AS total_revenue
FROM orders
WHERE order_status = 'COMPLETED';
"""

cursor.execute(query)
result = cursor.fetchone()

print("Total revenue from completed orders:", result[0])

connection.close()