import sqlite3
import time
from pathlib import Path

import sqlglot
from sqlglot import exp

from src.database import DB_PATH

from src.logger import logger

# Configuration
# --------------------------------------------------

MAX_RESULT_ROWS = 500
QUERY_TIMEOUT_SECONDS = 5

ALLOWED_TABLES = {
    "customers",
    "orders",
    "products",
}


# --------------------------------------------------
# 1. Validate SQL
# --------------------------------------------------

def validate_sql(query: str) -> str:
    """Validate a single read-only SELECT query."""

    if not isinstance(query, str) or not query.strip():
        raise ValueError("SQL query cannot be empty.")

    statements = sqlglot.parse(query, read="sqlite")

    if len(statements) != 1 or statements[0] is None:
        raise ValueError("Only one SQL statement is allowed.")

    parsed = statements[0]

    if not isinstance(parsed, exp.Select):
        raise ValueError("Only SELECT queries are allowed.")

    if parsed.args.get("into") is not None:
        raise ValueError("SELECT INTO queries are not allowed.")

    # Validate tables in the main query and nested queries.
    referenced_tables = list(parsed.find_all(exp.Table))

    if not referenced_tables:
        raise ValueError(
            "Queries must reference an approved database table."
        )

    for table in referenced_tables:
        if table.db or table.catalog:
            raise ValueError(
                "Qualified external tables are not allowed."
            )

        if not isinstance(table.this, exp.Identifier):
            raise ValueError(
                "Only regular database tables are allowed."
            )

        if table.args.get("pivots"):
            raise ValueError("PIVOT queries are not allowed.")

        table_name = table.name.lower()

        if table_name not in ALLOWED_TABLES:
            raise ValueError(
                f"Access to table '{table_name}' is not allowed."
            )

    # Enforce the maximum result limit.
    limit_expression = parsed.args.get("limit")

    if limit_expression is None:
        parsed = parsed.limit(MAX_RESULT_ROWS)
    else:
        limit_value = limit_expression.expression

        if (
            not isinstance(limit_value, exp.Literal)
            or limit_value.is_string
        ):
            raise ValueError(
                "SQL LIMIT must be a non-negative integer."
            )

        try:
            requested_limit = int(limit_value.this)
        except (TypeError, ValueError):
            raise ValueError(
                "SQL LIMIT must be a non-negative integer."
            ) from None

        if requested_limit < 0:
            raise ValueError("SQL LIMIT cannot be negative.")

        if requested_limit > MAX_RESULT_ROWS:
            parsed = parsed.limit(MAX_RESULT_ROWS)

    return parsed.sql(dialect="sqlite")


# --------------------------------------------------
# 2. Execute SQL Safely
# --------------------------------------------------

def execute_sql(query: str) -> list[dict]:
    """Validate and execute SQL using read-only SQLite access."""

    
    try:
        safe_query = validate_sql(query)
        logger.info("SQL query validation successful")
    except Exception:
        logger.exception("SQL query validation failed")
        raise


    db_uri = Path(DB_PATH).resolve().as_uri() + "?mode=ro"

    connection = sqlite3.connect(
        db_uri,
        uri=True,
        timeout=QUERY_TIMEOUT_SECONDS,
    )

    connection.row_factory = sqlite3.Row

    try:
        # Start measuring elapsed query execution time.
        start_time = time.monotonic()

        def query_deadline_exceeded() -> int:
            """Interrupt SQLite execution after the time budget."""
            return int(
                time.monotonic() - start_time
                >= QUERY_TIMEOUT_SECONDS
            )

        # SQLite checks this callback periodically while executing.
        connection.set_progress_handler(
            query_deadline_exceeded,
            1_000,
        )
        logger.info("Executing validated SQL query")
        cursor = connection.execute(safe_query)

        # Fetch at most MAX_RESULT_ROWS rows.
        rows = cursor.fetchmany(MAX_RESULT_ROWS)
        logger.info("SQL query executed successfully; rows returned: %d", len(rows))

        return [dict(row) for row in rows]

    except sqlite3.OperationalError as exc:
        logger.error("SQL execution failed: %s", exc)
        if "interrupted" in str(exc).lower():
            raise TimeoutError(
                "SQL execution exceeded the allowed time limit."
            ) from exc

        raise

    finally:
        connection.close()


# --------------------------------------------------
# 3. Manual Test
# --------------------------------------------------

if __name__ == "__main__":
    test_query = """
        SELECT SUM(order_total) AS total_revenue
        FROM orders
        WHERE order_status = 'COMPLETED';
    """

    print("Query result:")
    print(execute_sql(test_query))