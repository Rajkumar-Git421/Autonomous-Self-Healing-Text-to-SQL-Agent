import pytest

from src.sql_executor import (
    execute_sql,
    validate_sql,
    MAX_RESULT_ROWS,
)


# --------------------------------------------------
# 1. Successful SQL execution
# --------------------------------------------------

def test_completed_revenue():
    query = """
        SELECT SUM(order_total) AS total_revenue
        FROM orders
        WHERE order_status = 'COMPLETED'
    """

    result = execute_sql(query)

    assert len(result) == 1
    assert result[0]["total_revenue"] == 17000.0


# --------------------------------------------------
# 2. Reject DELETE queries
# --------------------------------------------------

def test_delete_query_is_rejected():
    query = "DELETE FROM orders"

    with pytest.raises(ValueError):
        validate_sql(query)


# --------------------------------------------------
# 3. Reject UPDATE queries
# --------------------------------------------------

def test_update_query_is_rejected():
    query = "UPDATE orders SET order_total = 0"

    with pytest.raises(ValueError):
        validate_sql(query)


# --------------------------------------------------
# 4. Reject multiple SQL statements
# --------------------------------------------------

def test_multiple_statements_are_rejected():
    query = """
        SELECT * FROM orders;
        DELETE FROM orders;
    """

    with pytest.raises(ValueError):
        validate_sql(query)


# --------------------------------------------------
# 5. Add a default result limit
# --------------------------------------------------

def test_select_query_gets_a_limit():
    query = "SELECT * FROM orders"

    safe_query = validate_sql(query)

    assert f"LIMIT {MAX_RESULT_ROWS}" in safe_query.upper()


# --------------------------------------------------
# 6. Reject unauthorized tables
# --------------------------------------------------

def test_unauthorized_table_is_rejected():
    query = "SELECT * FROM secret_table"

    with pytest.raises(ValueError, match="not allowed"):
        validate_sql(query)


# --------------------------------------------------
# 7. Cap excessively large LIMIT values
# --------------------------------------------------

def test_large_limit_is_capped():
    query = "SELECT * FROM orders LIMIT 1000000"

    safe_query = validate_sql(query)

    assert f"LIMIT {MAX_RESULT_ROWS}" in safe_query.upper()


# --------------------------------------------------
# 8. Reject negative LIMIT values
# --------------------------------------------------

def test_negative_limit_is_rejected():
    query = "SELECT * FROM orders LIMIT -1"

    with pytest.raises(ValueError):
        validate_sql(query)


# --------------------------------------------------
# 9. Reject unauthorized tables in subqueries
# --------------------------------------------------

def test_unauthorized_table_in_subquery_is_rejected():
    query = """
        SELECT customer_id
        FROM orders
        WHERE customer_id IN (
            SELECT customer_id FROM secret_table
        )
    """

    with pytest.raises(ValueError, match="not allowed"):
        validate_sql(query)


# --------------------------------------------------
# 10. Reject schema-qualified tables
# --------------------------------------------------

def test_qualified_table_is_rejected():
    query = "SELECT * FROM external_db.customers"

    with pytest.raises(
        ValueError,
        match="Qualified external tables",
    ):
        validate_sql(query)


# --------------------------------------------------
# 11. Test query execution timeout
def test_expensive_query_is_interrupted(monkeypatch):
    import src.sql_executor as executor

    # Make the deadline already expired when execution starts.
    monkeypatch.setattr(
        executor,
        "QUERY_TIMEOUT_SECONDS",
        0,
    )

    query = """
        SELECT COUNT(*)
        FROM orders AS a
        CROSS JOIN orders AS b
        CROSS JOIN orders AS c
        CROSS JOIN orders AS d
        CROSS JOIN orders AS e
        CROSS JOIN orders AS f
    """

    with pytest.raises(TimeoutError):
        executor.execute_sql(query)

def test_execution_never_returns_more_than_max_rows():
    from src.sql_executor import MAX_RESULT_ROWS, execute_sql

    query = """
        SELECT a.order_id AS order_id
        FROM orders AS a
        CROSS JOIN orders AS b
        CROSS JOIN orders AS c
        CROSS JOIN orders AS d
        CROSS JOIN orders AS e
        CROSS JOIN orders AS f
    """

    results = execute_sql(query)

    assert len(results) <= MAX_RESULT_ROWS