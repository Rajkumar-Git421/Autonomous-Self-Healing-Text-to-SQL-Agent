
from fastapi.testclient import TestClient
from unittest.mock import patch

from api.main import app


client = TestClient(app)


def test_home_endpoint():
    """The API health endpoint should respond successfully."""

    response = client.get("/")

    assert response.status_code == 200
    assert "running" in response.json()["message"].lower()


def test_ask_endpoint_success():
    """The API should return the agent's successful result."""

    mock_result = {
        "question": "What is the total revenue from completed orders?",
        "sql": (
            "SELECT SUM(order_total) AS total_revenue "
            "FROM orders WHERE order_status = 'COMPLETED';"
        ),
        "results": [{"total_revenue": 17000.0}],
        "error": None,
        "attempts": 0,
        "is_in_scope": True,
    }

    with patch(
        "api.main.text_to_sql_agent.invoke",
        return_value=mock_result,
    ):
        response = client.post(
            "/ask",
            json={
                "question": (
                    "What is the total revenue from completed orders?"
                )
            },
        )

    assert response.status_code == 200

    data = response.json()

    assert data["results"][0]["total_revenue"] == 17000.0
    assert data["error"] is None
    assert data["repair_attempts"] == 0


def test_ask_endpoint_out_of_scope():
    """The API should return the agent's out-of-scope message."""

    mock_result = {
        "question": "What is machine learning?",
        "sql": None,
        "results": None,
        "error": (
            "I can only answer questions related to the company database."
        ),
        "attempts": 0,
        "is_in_scope": False,
    }

    with patch(
        "api.main.text_to_sql_agent.invoke",
        return_value=mock_result,
    ):
        response = client.post(
            "/ask",
            json={"question": "What is machine learning?"},
        )

    assert response.status_code == 200

    data = response.json()

    assert data["sql"] is None
    assert data["results"] is None
    assert data["error"] is not None


def test_empty_question_is_rejected():
    """An empty question should be rejected by request validation."""

    response = client.post(
        "/ask",
        json={"question": ""},
    )

    assert response.status_code == 422


def test_missing_question_is_rejected():
    """A request without the question field should be rejected."""

    response = client.post("/ask", json={})

    assert response.status_code == 422


def test_ask_endpoint_returns_natural_language_answer():
    """A successful query should include a natural-language answer."""

    mock_result = {
        "question": "What is the total revenue from completed orders?",
        "sql": (
            "SELECT SUM(order_total) AS total_revenue "
            "FROM orders WHERE order_status = 'COMPLETED';"
        ),
        "results": [{"total_revenue": 17000.0}],
        "error": None,
        "attempts": 0,
        "is_in_scope": True,
    }

    with (
        patch(
            "api.main.text_to_sql_agent.invoke",
            return_value=mock_result,
        ),
        patch(
            "api.main.generate_answer",
            return_value=(
                "The total revenue from completed orders is $17,000."
            ),
        ) as mock_answer,
    ):
        response = client.post(
            "/ask",
            json={
                "question": "What is the total revenue from completed orders?"
            },
        )

    assert response.status_code == 200

    data = response.json()

    assert data["answer"] == (
        "The total revenue from completed orders is $17,000."
    )
    assert data["results"][0]["total_revenue"] == 17000.0
    mock_answer.assert_called_once()


def test_answer_generation_failure_preserves_results():
    """If answer generation fails, database results should remain available."""

    mock_result = {
        "question": "What is the total revenue from completed orders?",
        "sql": (
            "SELECT SUM(order_total) AS total_revenue "
            "FROM orders WHERE order_status = 'COMPLETED';"
        ),
        "results": [{"total_revenue": 17000.0}],
        "error": None,
        "attempts": 0,
        "is_in_scope": True,
    }

    with (
        patch(
            "api.main.text_to_sql_agent.invoke",
            return_value=mock_result,
        ),
        patch(
            "api.main.generate_answer",
            side_effect=RuntimeError("Simulated Groq failure"),
        ),
    ):
        response = client.post(
            "/ask",
            json={
                "question": "What is the total revenue from completed orders?"
            },
        )

    assert response.status_code == 200

    data = response.json()

    assert data["results"][0]["total_revenue"] == 17000.0
    assert data["error"] is None
    assert data["answer"] is not None
