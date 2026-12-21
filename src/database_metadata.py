
import sqlite3


class DatabaseMetadata:

    def __init__(self, db_path):
        self.db_path = db_path

    def get_connection(self):
        return sqlite3.connect(self.db_path)

    # Get all table names
    def get_tables(self):

        conn = self.get_connection()

        cursor = conn.cursor()

        cursor.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name NOT LIKE 'sqlite_%'
        """)

        tables = [row[0] for row in cursor.fetchall()]

        conn.close()

        return tables

    # Get total number of tables
    def get_total_tables(self):

        return len(self.get_tables())

    # Get total rows in a table
    def get_total_rows(self, table_name):

        tables = self.get_tables()

        if table_name not in tables:
            raise ValueError("Table does not exist")

        conn = self.get_connection()

        cursor = conn.cursor()

        cursor.execute(
            f'SELECT COUNT(*) FROM "{table_name}"'
        )

        total = cursor.fetchone()[0]

        conn.close()

        return total

    # Get columns and data types
    def get_columns(self, table_name):

        tables = self.get_tables()

        if table_name not in tables:
            raise ValueError("Table does not exist")

        conn = self.get_connection()

        cursor = conn.cursor()

        cursor.execute(
            f'PRAGMA table_info("{table_name}")'
        )

        columns = cursor.fetchall()

        conn.close()

        return [
            {
                "column_name": col[1],
                "data_type": col[2],
                "primary_key": bool(col[5])
            }
            for col in columns
        ]

    # Get total number of columns in a table
    def get_total_columns(self, table_name):

        return len(self.get_columns(table_name))

    # Get complete database information
    def get_database_summary(self):

        tables = self.get_tables()

        summary = {}

        for table in tables:

            summary[table] = {
                "total_rows": self.get_total_rows(table),
                "columns": self.get_columns(table)
            }

        return {
            "total_tables": len(tables),
            "tables": summary
        }
