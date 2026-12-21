
import os
import json
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq

from src.database import get_schema

from src.logger import logger

# 1. Initialize Groq

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY is missing from .env")

client = Groq(api_key=api_key)

MODEL_NAME = "openai/gpt-oss-20b"

# 2. Schema Linking

def link_schema(question: str) -> dict:
    """
    Identify the tables and columns relevant to the question.
    Returns a subset of the database schema.
    """

    schema = get_schema()

    prompt = f"""
You are a database schema-linking assistant.

Your task is to identify which database tables and columns
are relevant to answering the user's question.

FULL DATABASE SCHEMA:
{json.dumps(schema, indent=2)}

RULES:
1. Select only existing tables and columns.
2. Use exact table and column names from the schema.
3. Include columns needed for filtering, joining, grouping,
   sorting, and calculating the answer.
4. If a question requires multiple tables, include all
   relevant tables and the columns needed to join them.
5. Do not invent tables or columns.
6. If the question cannot be answered using the schema,
   return exactly CANNOT_ANSWER.
7. Return valid JSON only, with this format:
{{
  "tables": {{
    "table_name": ["column1", "column2"]
  }}
}}

USER QUESTION:
{question}
"""

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": (
                    "Identify relevant database schema elements. "
                    "Never invent table or column names."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )

    content = response.choices[0].message.content

    if not content:
        raise ValueError("Schema linker returned an empty response.")

    content = content.strip()

    if content == "CANNOT_ANSWER":
        return {}

    # Parse the JSON response.
    try:
        linked_schema = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ValueError(
            "Schema linker returned invalid JSON."
        ) from exc

    # Verify every selected table and column against the real schema.
    selected = linked_schema.get("tables")

    if not isinstance(selected, dict) or not selected:
        raise ValueError("Schema linker returned no valid tables.")

    verified_schema = {}

    for table_name, column_names in selected.items():
        if table_name not in schema:
            raise ValueError(
                f"Schema linker selected an unknown table: {table_name}"
            )

        actual_columns = {
            column["column"] for column in schema[table_name]
        }

        if not isinstance(column_names, list):
            raise ValueError("Selected columns must be a list.")

        if not column_names:
            raise ValueError(
                f"No columns selected for table: {table_name}"
            )

        for column_name in column_names:
            if column_name not in actual_columns:
                raise ValueError(
                    f"Unknown column {column_name} in {table_name}"
                )

        verified_schema[table_name] = [
            column
            for column in schema[table_name]
            if column["column"] in column_names
        ]

    return verified_schema

# 3. Generate SQL Using Linked Schema

def generate_sql(question: str) -> str:
    """Convert a question into SQL using explicit schema linking."""

    logger.info("SQL generation started")

    linked_schema = link_schema(question)

    if not linked_schema:
        return "CANNOT_ANSWER"

    prompt = f"""
You are a Text-to-SQL assistant for a company sales database.

RELEVANT DATABASE SCHEMA:
{json.dumps(linked_schema, indent=2)}

USER QUESTION:
{question}

RULES:
1. Generate SQLite-compatible SQL only.
2. Generate exactly one SELECT query.
3. Use only the tables and columns in the relevant schema.
4. Never generate INSERT, UPDATE, DELETE, DROP, or other
   data-modifying statements.
5. Do not use Markdown code fences.
6. Return only the SQL query.
7. If the question cannot be answered using the relevant
   schema, return exactly: CANNOT_ANSWER
8. For order_status, use the exact value 'COMPLETED'
   when the user asks for completed orders.
9. Use valid joins when multiple tables are required.
"""

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": (
                    "Generate accurate, read-only SQLite queries "
                    "using only the supplied schema."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )
    logger.info("SQL generation completed successfully")

    sql = response.choices[0].message.content

    if not sql:
        raise ValueError("The SQL generator returned an empty response.")

    return sql.strip()

# 4. Test Schema Linking and SQL Generation

if __name__ == "__main__":

    question = "Which customers placed completed orders?"

    print("User question:")
    print(question)

    print("\nLinked schema:")
    print(json.dumps(link_schema(question), indent=2))

    print("\nGenerated SQL:")
    print(generate_sql(question))
