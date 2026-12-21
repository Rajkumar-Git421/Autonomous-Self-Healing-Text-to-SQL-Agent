
# src/agent_graph.py

import re
from typing import TypedDict, Optional, Any

from langgraph.graph import StateGraph, START, END

from src.sql_generator import generate_sql
from src.sql_executor import execute_sql
from src.self_healing import repair_sql
from src.database import get_connection, get_schema


MAX_REPAIR_ATTEMPTS = 3


# ============================================================
# 1. AGENT STATE
# ============================================================

class AgentState(TypedDict):
    question: str
    sql: Optional[str]
    results: Optional[list[dict[str, Any]]]
    error: Optional[str]
    attempts: int
    is_in_scope: Optional[bool]
    intent: Optional[str]
    metadata_answer: Optional[str]


# ============================================================
# 2. INTENT DETECTION
# ============================================================

def detect_intent(question: str) -> str:
    question = question.lower().strip()

    metadata_patterns = [
        r"\bhow many tables\b",
        r"\bhow many columns\b",
        r"\bhow many rows\b",
        r"\bhow many records\b",
        r"\bnumber of tables\b",
        r"\bnumber of columns\b",
        r"\bnumber of rows\b",
        r"\btotal tables\b",
        r"\btotal columns\b",
        r"\btotal rows\b",
        r"\btotal records\b",
        r"\btable names\b",
        r"\bcolumn names\b",
        r"\bshow tables\b",
        r"\blist tables\b",
        r"\bshow columns\b",
        r"\blist columns\b",
        r"\bdatabase schema\b",
        r"\bdatabase structure\b",
        r"\bdatabase summary\b",
        r"\bdatabase information\b",
        r"\btable schema\b",
        r"\btable structure\b",
        r"\bdata types?\b",
        r"\bdescribe\b",
        r"\bstructure of\b",
        r"\bschema of\b",
        r"\bcolumns of\b",
        r"\bfields of\b",
        r"\bshow database\b",
        r"\bdescribe database\b",
        r"\bwhat tables\b",
        r"\bwhich tables\b",
    ]

    if any(re.search(p, question) for p in metadata_patterns):
        return "metadata"

    return "sql"


# ============================================================
# 3. QUESTION VALIDATION
# ============================================================

def validate_question_node(state: AgentState) -> dict:
    question = state["question"].strip().lower()

    intent = detect_intent(question)

    if intent == "metadata":
        return {
            "is_in_scope": True,
            "intent": "metadata",
            "sql": None,
            "results": None,
            "error": None,
            "metadata_answer": None,
            "attempts": 0,
        }

    allowed_topics = [
        "customer", "customers",
        "order", "orders",
        "product", "products",
        "revenue", "sales",
        "price", "prices",
        "total", "count", "average", "avg",
        "highest", "lowest", "maximum", "minimum",
        "completed", "cancelled", "canceled",
        "city", "cities",
        "show", "list", "find", "how many",
        "how much", "which", "compare",
        "amount", "status", "business",
    ]

    is_in_scope = any(
        topic in question for topic in allowed_topics
    )

    if is_in_scope:
        return {
            "is_in_scope": True,
            "intent": "sql",
            "sql": None,
            "results": None,
            "error": None,
            "metadata_answer": None,
            "attempts": 0,
        }

    return {
        "is_in_scope": False,
        "intent": None,
        "sql": None,
        "results": None,
        "metadata_answer": None,
        "attempts": 0,
        "error": (
            "I can only answer questions about the company "
            "database, including its structure, customers, "
            "orders, products, sales, and revenue."
        ),
    }


# ============================================================
# 4. ROUTE AFTER VALIDATION
# ============================================================

def route_after_validation(state: AgentState) -> str:
    if not state.get("is_in_scope"):
        return "finish"

    if state.get("intent") == "metadata":
        return "metadata"

    return "generate"


# ============================================================
# 5. DATABASE METADATA NODE
# ============================================================

def database_metadata_node(state: AgentState) -> dict:
    question = state["question"].lower().strip()

    try:
        schema = get_schema()
        tables = list(schema.keys())

        if not tables:
            return {
                "metadata_answer": "No tables found in the database.",
                "sql": None,
                "results": None,
                "error": None,
            }

        # Detect table mentioned in question
        selected_table = None

        for table in tables:
            variants = {
                table.lower(),
                table.lower().rstrip("s"),
            }

            for variant in variants:
                pattern = (
                    r"(?<!\w)"
                    + re.escape(variant)
                    + r"(?!\w)"
                )

                if re.search(pattern, question):
                    selected_table = table
                    break

            if selected_table:
                break

        # Fetch row counts
        connection = get_connection()

        try:
            row_counts = {}

            for table in tables:
                safe_table = table.replace('"', '""')

                row = connection.execute(
                    f'SELECT COUNT(*) FROM "{safe_table}"'
                ).fetchone()

                row_counts[table] = row[0]
        finally:
            connection.close()

        total_tables = len(tables)
        total_rows = sum(row_counts.values())
        total_columns = sum(
            len(columns) for columns in schema.values()
        )

        # ----------------------------------------
        # A. TABLE-SPECIFIC QUESTIONS
        # ----------------------------------------

        if selected_table:
            columns = schema[selected_table]
            table_rows = row_counts[selected_table]
            table_columns = len(columns)

            if re.search(r"\b(rows?|records?)\b", question):
                answer = (
                    f"The {selected_table} table contains "
                    f"{table_rows} rows."
                )

            elif re.search(
                r"\b(how many|number of|total)\s+columns\b",
                question
            ):
                answer = (
                    f"The {selected_table} table contains "
                    f"{table_columns} columns."
                )

            elif re.search(
                r"\b(columns?|fields?|schema|structure|"
                r"data types?|describe)\b",
                question
            ):
                details = "\n".join(
                    f"- {col['column']} "
                    f"({col['type'] or 'Unknown'})"
                    for col in columns
                )

                answer = (
                    f"Table: {selected_table}\n"
                    f"Total Columns: {table_columns}\n"
                    f"Column Details:\n{details}"
                )

            else:
                column_names = [
                    col["column"] for col in columns
                ]

                answer = (
                    f"Table: {selected_table}\n"
                    f"Total Rows: {table_rows}\n"
                    f"Total Columns: {table_columns}\n"
                    f"Column Names: {', '.join(column_names)}"
                )

        # ----------------------------------------
        # B. DATABASE-WIDE QUESTIONS
        # ----------------------------------------

        elif re.search(r"\b(tables?|table names)\b", question):
            answer = (
                f"Your database contains {total_tables} tables:\n\n"
                + "\n".join(f"- {table}" for table in tables)
            )

        elif re.search(r"\b(columns?)\b", question):
            answer = (
                f"Your database contains {total_columns} "
                f"columns across {total_tables} tables."
            )

        elif re.search(r"\b(rows?|records?)\b", question):
            answer = (
                f"Your database contains {total_rows} "
                f"records across {total_tables} tables."
            )

        elif re.search(
            r"\b(schema|structure|data types?)\b",
            question
        ):
            details = []

            for table, columns in schema.items():
                details.append(f"\nTable: {table}")

                for col in columns:
                    details.append(
                        f"- {col['column']} "
                        f"({col['type'] or 'Unknown'})"
                    )

            answer = "\n".join(details)

        else:
            details = []

            for table in tables:
                details.append(
                    f"{table}: {row_counts[table]} rows, "
                    f"{len(schema[table])} columns"
                )

            answer = (
                "DATABASE SUMMARY\n\n"
                f"Total Tables: {total_tables}\n"
                f"Total Rows: {total_rows}\n"
                f"Total Columns: {total_columns}\n\n"
                "TABLE DETAILS:\n"
                + "\n".join(details)
            )

        return {
            "metadata_answer": answer,
            "sql": None,
            "results": None,
            "error": None,
        }

    except Exception as exc:
        return {
            "metadata_answer": None,
            "error": f"Metadata analysis failed: {exc}",
        }


# ============================================================
# 6. GENERATE SQL
# ============================================================

def generate_node(state: AgentState) -> dict:
    try:
        sql = generate_sql(state["question"])

        if not sql or not sql.strip():
            raise ValueError(
                "The SQL generator returned an empty query."
            )

        sql = sql.strip()

        if sql.upper() == "CANNOT_ANSWER":
            raise ValueError(
                "The question cannot be answered using "
                "the available database schema."
            )

        return {
            "sql": sql,
            "results": None,
            "error": None,
        }

    except Exception as exc:
        return {
            "sql": None,
            "results": None,
            "error": f"SQL generation failed: {exc}",
        }


# ============================================================
# 7. ROUTE AFTER GENERATION
# ============================================================

def route_after_generation(state: AgentState) -> str:
    if state.get("error") or not state.get("sql"):
        return "finish"

    return "execute"


# ============================================================
# 8. EXECUTE SQL
# ============================================================

def execute_node(state: AgentState) -> dict:
    try:
        sql = state.get("sql")

        if not sql:
            raise ValueError(
                "No SQL query is available to execute."
            )

        results = execute_sql(sql)

        return {
            "results": results,
            "error": None,
        }

    except Exception as exc:
        return {
            "results": None,
            "error": str(exc),
        }


# ============================================================
# 9. ROUTE AFTER EXECUTION
# ============================================================

def route_after_execution(state: AgentState) -> str:
    if state.get("error") is None:
        return "finish"

    if not state.get("sql"):
        return "finish"

    if state.get("attempts", 0) >= MAX_REPAIR_ATTEMPTS:
        return "finish"

    return "repair"


# ============================================================
# 10. REPAIR SQL
# ============================================================

def repair_node(state: AgentState) -> dict:
    try:
        repaired_sql = repair_sql(
            question=state["question"],
            failed_sql=state.get("sql") or "",
            error_message=state.get("error") or "",
        )

        if not repaired_sql or not repaired_sql.strip():
            raise ValueError(
                "The repair model returned an empty query."
            )

        repaired_sql = repaired_sql.strip()

        if repaired_sql.upper() == "CANNOT_ANSWER":
            raise ValueError(
                "The repair model could not correct the query."
            )

        return {
            "sql": repaired_sql,
            "results": None,
            "error": None,
            "attempts": state.get("attempts", 0) + 1,
        }

    except Exception as exc:
        return {
            "results": None,
            "error": f"SQL repair failed: {exc}",
            "attempts": state.get("attempts", 0) + 1,
        }


# ============================================================
# 11. BUILD LANGGRAPH WORKFLOW
# ============================================================

workflow = StateGraph(AgentState)

workflow.add_node(
    "validate_question", validate_question_node
)
workflow.add_node(
    "metadata", database_metadata_node
)
workflow.add_node(
    "generate", generate_node
)
workflow.add_node(
    "execute", execute_node
)
workflow.add_node(
    "repair", repair_node
)

workflow.add_edge(START, "validate_question")

workflow.add_conditional_edges(
    "validate_question",
    route_after_validation,
    {
        "metadata": "metadata",
        "generate": "generate",
        "finish": END,
    },
)

workflow.add_edge("metadata", END)

workflow.add_conditional_edges(
    "generate",
    route_after_generation,
    {
        "execute": "execute",
        "finish": END,
    },
)

workflow.add_conditional_edges(
    "execute",
    route_after_execution,
    {
        "finish": END,
        "repair": "repair",
    },
)

workflow.add_edge("repair", "execute")

app = workflow.compile()


# ============================================================
# 12. TEST AGENT
# ============================================================

if __name__ == "__main__":

    test_questions = [
        "How many tables are in my database?",
        "How many columns are in my database?",
        "How many rows are in customers?",
        "Show the structure of orders.",
        "Describe products.",
        "What are the data types in customers?",
        "Show the database schema.",
        "What is the total revenue from completed orders?",
        "What is machine learning?",
    ]

    for question in test_questions:

        initial_state: AgentState = {
            "question": question,
            "sql": None,
            "results": None,
            "error": None,
            "attempts": 0,
            "is_in_scope": None,
            "intent": None,
            "metadata_answer": None,
        }

        final_state = app.invoke(
            initial_state,
            config={"recursion_limit": 15},
        )

        print("\n" + "=" * 65)
        print("QUESTION:", question)
        print("INTENT:", final_state.get("intent"))
        print("SQL:", final_state.get("sql"))
        print("RESULTS:", final_state.get("results"))
        print(
            "METADATA ANSWER:",
            final_state.get("metadata_answer")
        )
        print("ERROR:", final_state.get("error"))
        print(
            "REPAIR ATTEMPTS:",
            final_state.get("attempts")
        )
        print("=" * 65)
