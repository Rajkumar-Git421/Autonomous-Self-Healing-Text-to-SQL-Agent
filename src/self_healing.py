
import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq

from src.database import get_schema
from src.logger import logger
from src.sql_generator import generate_sql
from src.sql_executor import execute_sql


# 1. Initialize Groq

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY is missing from .env")

client = Groq(api_key=api_key)

MODEL_NAME = "openai/gpt-oss-20b"


# 2. Repair Failed SQL

def repair_sql(
    question: str,
    failed_sql: str,
    error_message: str,
) -> str:
    """
    Generate corrected SQL using the original question,
    failed SQL, database schema, and execution error.
    """

    logger.info("SQL repair started")

    try:
        schema = get_schema()

        prompt = f"""
You are a SQL debugging assistant for a company sales database.

DATABASE SCHEMA:
{schema}

USER QUESTION:
{question}

FAILED SQL QUERY:
{failed_sql}

ERROR MESSAGE:
{error_message}

RULES:
1. Identify and fix the SQL error.
2. Generate SQLite-compatible SQL only.
3. Generate exactly one SELECT query.
4. Use only existing tables and columns.
5. Do not generate INSERT, UPDATE, DELETE, DROP,
   or any other data-modifying statements.
6. Do not use Markdown code fences.
7. Return only the corrected SQL query.
8. If the question cannot be answered using the schema,
   return exactly CANNOT_ANSWER.
9. For order_status, use the exact value 'COMPLETED'
   when the user asks for completed orders.
"""

        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Repair SQL errors and return a single "
                        "read-only SQLite SELECT query."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            temperature=0,
        )

        corrected_sql = response.choices[0].message.content

        if not corrected_sql or not corrected_sql.strip():
            raise ValueError(
                "The SQL repair model returned an empty response."
            )

        corrected_sql = corrected_sql.strip()

        if corrected_sql == "CANNOT_ANSWER":
            logger.warning(
                "SQL repair determined the question cannot be answered"
            )
            return corrected_sql

        logger.info("SQL repair generated a candidate query")

        return corrected_sql

    except Exception:
        logger.exception("SQL repair failed")
        raise


# 3. Execute and Self-Heal

def ask_with_self_healing(
    question: str,
    max_retries: int = 3,
):
    """
    Generate SQL, execute it, and retry with repaired SQL
    when generation or execution fails.

    Returns:
        (sql, results) on success.
        (None, None) if all attempts fail.
    """

    logger.info("Self-healing workflow started")

    sql = None

    try:
        sql = generate_sql(question)

        if not sql or sql == "CANNOT_ANSWER":
            logger.warning(
                "SQL generation could not answer the question"
            )
            return None, None

    except Exception:
        logger.exception("Initial SQL generation failed")
        return None, None

    for attempt in range(max_retries + 1):

        try:
            logger.info(
                "Executing SQL; attempt %d of %d",
                attempt + 1,
                max_retries + 1,
            )

            results = execute_sql(sql)

            logger.info(
                "Self-healing workflow completed successfully"
            )

            return sql, results

        except Exception as exc:

            logger.warning(
                "SQL execution failed on attempt %d: %s",
                attempt + 1,
                exc,
            )

            if attempt >= max_retries:
                logger.error(
                    "Maximum SQL repair attempts reached"
                )
                return None, None

            try:
                logger.info(
                    "Attempting SQL repair %d of %d",
                    attempt + 1,
                    max_retries,
                )

                sql = repair_sql(
                    question=question,
                    failed_sql=sql,
                    error_message=str(exc),
                )

                if not sql or sql == "CANNOT_ANSWER":
                    logger.warning(
                        "SQL repair did not produce a usable query"
                    )
                    return None, None

            except Exception:
                logger.exception(
                    "Self-healing stopped because SQL repair failed"
                )
                return None, None

    return None, None


# 4. Test Self-Healing

if __name__ == "__main__":

    test_question = "What is the total revenue from completed orders?"

    print("User question:")
    print(test_question)

    sql, results = ask_with_self_healing(test_question)

    print("\nGenerated SQL:")
    print(sql)

    print("\nQuery results:")
    print(results)
