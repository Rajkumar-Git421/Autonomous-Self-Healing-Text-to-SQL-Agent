
from sql_generator import generate_sql
from sql_executor import execute_sql


def ask_database(question: str):
    print(f"\nQuestion: {question}")

    # Step 1: Generate SQL using Groq
    query = generate_sql(question)
    print(f"\nGenerated SQL:\n{query}")

    # Step 2: Validate and execute SQL
    try:
        results = execute_sql(query)
        print(f"\nResults:\n{results}")
        return results

    except Exception as error:
        print(f"\nExecution failed: {error}")
        return None


if __name__ == "__main__":
    ask_database(
        "What is the total revenue from completed orders?"
    )
