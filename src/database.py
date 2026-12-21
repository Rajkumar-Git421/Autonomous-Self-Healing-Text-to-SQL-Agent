#Instead of writing database connection code in every Python file, we'll create one reusable function.

import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "company_sales.db"


def get_connection():
    """Create a connection to the company sales database."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def get_schema():
    """Return table names and their column definitions."""
    with get_connection() as connection:
        tables = connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """).fetchall()

        schema = {}

        for table in tables:
            table_name = table["name"]

            columns = connection.execute(
                f'PRAGMA table_info("{table_name}")'
            ).fetchall()

            schema[table_name] = [
                {
                    "column": column["name"],
                    "type": column["type"],
                    "primary_key": bool(column["pk"]),
                }
                for column in columns
            ]

        return schema


if __name__ == "__main__":
    print("Database schema:")

    for table_name, columns in get_schema().items():
        print(f"\nTable: {table_name}")

        for column in columns:
            print(
                f"  {column['column']} "
                f"({column['type']})"
            )