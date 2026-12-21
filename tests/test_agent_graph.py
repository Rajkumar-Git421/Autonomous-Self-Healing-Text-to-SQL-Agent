
from unittest.mock import patch

from src.agent_graph import app


def initial_state(question: str) -> dict:
    return {
        "question": question,
        "sql": None,
        "results": None,
        "error": None,
        "attempts": 0,
        "is_in_scope": None,
    }


def test_successful_query_without_repair():
    """A valid business question should return results."""

    with patch(
        "src.agent_graph.generate_sql",
        return_value=(
            "SELECT SUM(order_total) AS total_revenue "
            "FROM orders WHERE order_status = 'COMPLETED'"
        ),
    ):
        result = app.invoke(initial_state(
            "What is the total revenue from completed orders?"
        ))

    assert result["error"] is None
    assert result["results"][0]["total_revenue"] == 17000.0
    assert result["attempts"] == 0


def test_broken_sql_is_repaired():
    """An invalid column should trigger the repair function."""

    broken_sql = "SELECT SUM(revenue) FROM orders"

    repaired_sql = (
        "SELECT SUM(order_total) AS total_revenue "
        "FROM orders WHERE order_status = 'COMPLETED'"
    )

    with (
        patch(
            "src.agent_graph.generate_sql",
            return_value=broken_sql,
        ),
        patch(
            "src.agent_graph.repair_sql",
            return_value=repaired_sql,
        ) as mock_repair,
    ):
        result = app.invoke(initial_state(
            "What is the total revenue from completed orders?"
        ))

    mock_repair.assert_called_once()

    assert result["error"] is None
    assert result["results"][0]["total_revenue"] == 17000.0
    assert result["attempts"] == 1


def test_unrelated_question_is_rejected():
    """An unrelated question should not call the SQL generator."""

    with patch("src.agent_graph.generate_sql") as mock_generate:
        result = app.invoke(
            initial_state("What is machine learning?")
        )

    mock_generate.assert_not_called()

    assert result["is_in_scope"] is False
    assert result["sql"] is None
    assert result["results"] is None
    assert result["error"] is not None
    assert result["attempts"] == 0

def test_sql_generation_failure_does_not_trigger_repair():
    from unittest.mock import patch
    from src.agent_graph import app

    initial_state = {
        "question": "Show completed orders",
        "sql": None,
        "results": None,
        "error": None,
        "attempts": 0,
        "is_in_scope": None,
    }

    with patch(
        "src.agent_graph.generate_sql",
        side_effect=RuntimeError("Simulated generation failure"),
    ), patch(
        "src.agent_graph.repair_sql"
    ) as mock_repair:
        final_state = app.invoke(
            initial_state,
            config={"recursion_limit": 15},
        )

    assert final_state["sql"] is None
    assert final_state["error"] is not None
    assert final_state["attempts"] == 0
    mock_repair.assert_not_called()

def test_agent_stops_after_max_repair_attempts():
    from unittest.mock import patch
    from src.agent_graph import app, MAX_REPAIR_ATTEMPTS

    initial_state = {
        "question": "Show completed orders",
        "sql": None,
        "results": None,
        "error": None,
        "attempts": 0,
        "is_in_scope": None,
    }

    with patch(
        "src.agent_graph.generate_sql",
        return_value="SELECT * FROM orders WHERE",
    ), patch(
        "src.agent_graph.execute_sql",
        side_effect=ValueError("Simulated SQL execution failure"),
    ), patch(
        "src.agent_graph.repair_sql",
        return_value="SELECT * FROM orders WHERE",
    ) as mock_repair:
        final_state = app.invoke(
            initial_state,
            config={"recursion_limit": 15},
        )

    assert mock_repair.call_count == MAX_REPAIR_ATTEMPTS
    assert final_state["attempts"] == MAX_REPAIR_ATTEMPTS
    assert final_state["error"] is not None