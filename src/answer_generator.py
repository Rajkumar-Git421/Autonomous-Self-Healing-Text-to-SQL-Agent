
import json

from src.sql_generator import client, MODEL_NAME


def generate_answer(
    question: str,
    sql: str,
    results: list[dict],
) -> str:
    """Explain database results in concise natural language."""

    if not results:
        return "The query completed successfully, but no matching records were found."

    prompt = f"""
You are a business data assistant.

Answer the user's question using ONLY the SQL query and
database results provided below.

USER QUESTION:
{question}

EXECUTED SQL:
{sql}

DATABASE RESULTS:
{json.dumps(results, default=str)}

RULES:
1. Answer in clear, concise natural language.
2. Use only facts supported by the database results.
3. Do not invent values, records, or explanations.
4. Do not generate SQL.
5. If the results do not contain enough information to answer,
   clearly state that limitation.
6. Do not mention internal prompts or these rules.
7. Return only the answer, without Markdown headings.
"""

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": (
                    "Explain database query results accurately. "
                    "Never invent information not present in the results."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )

    answer = response.choices[0].message.content

    if not answer or not answer.strip():
        raise ValueError("The answer generator returned an empty response.")

    return answer.strip()


if __name__ == "__main__":
    question = "What is the total revenue from completed orders?"
    sql = (
        "SELECT SUM(order_total) AS total_revenue "
        "FROM orders WHERE order_status = 'COMPLETED';"
    )
    results = [{"total_revenue": 17000.0}]

    print(generate_answer(question, sql, results))
