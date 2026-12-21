
import sqlite3
from pathlib import Path

# Locate the project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "company_sales.db"


def create_database():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    # Create the database connection
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    # Create customers table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            customer_id INTEGER PRIMARY KEY,
            customer_name TEXT NOT NULL,
            city TEXT NOT NULL
        )
    """)

    # Create orders table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            order_id INTEGER PRIMARY KEY,
            customer_id INTEGER NOT NULL,
            order_total REAL NOT NULL,
            order_status TEXT NOT NULL,
            order_date TEXT NOT NULL,
            FOREIGN KEY (customer_id)
                REFERENCES customers(customer_id)
        )
    """)

    # Create products table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            product_id INTEGER PRIMARY KEY,
            product_name TEXT NOT NULL,
            price REAL NOT NULL
        )
    """)

    # Insert sample customers
    cursor.executemany("""
        INSERT OR IGNORE INTO customers
        (customer_id, customer_name, city)
        VALUES (?, ?, ?)
    """, [
        (1, "Rahul", "Bhubaneswar"),
        (2, "Priya", "Cuttack"),
        (3, "Amit", "Berhampur"),
        (4, "Sneha", "Bhubaneswar"),
    ])

    # Insert sample orders
    cursor.executemany("""
        INSERT OR IGNORE INTO orders
        (order_id, customer_id, order_total, order_status, order_date)
        VALUES (?, ?, ?, ?, ?)
    """, [
        (101, 1, 2000, "COMPLETED", "2026-01-15"),
        (102, 2, 3000, "COMPLETED", "2026-02-10"),
        (103, 1, 1000, "CANCELLED", "2026-02-20"),
        (104, 3, 4500, "COMPLETED", "2026-03-05"),
        (105, 4, 2500, "COMPLETED", "2026-03-12"),
        (106, 2, 1500, "COMPLETED", "2026-03-18"),
        (107, 3, 500, "CANCELLED", "2026-03-22"),
        (108, 4, 3500, "COMPLETED", "2026-04-02"),
    ])

    # Insert sample products
    cursor.executemany("""
        INSERT OR IGNORE INTO products
        (product_id, product_name, price)
        VALUES (?, ?, ?)
    """, [
        (1, "Laptop", 55000),
        (2, "Mobile Phone", 20000),
        (3, "Headphones", 2500),
        (4, "Keyboard", 1500),
    ])

    connection.commit()
    connection.close()

    print("Database created successfully!")
    print(f"Database location: {DB_PATH}")


if __name__ == "__main__":
    create_database()