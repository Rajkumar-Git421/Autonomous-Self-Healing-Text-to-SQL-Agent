# Autonomous Self-Healing Text-to-SQL Agent

An AI-powered Text-to-SQL system that converts natural language questions into SQL queries, executes them safely, and automatically repairs failed SQL queries using an intelligent agent workflow.

## Overview

The Autonomous Self-Healing Text-to-SQL Agent allows users to interact with a relational database using natural language instead of writing SQL manually.

It uses Groq LLM for SQL generation and LangGraph to manage the agent workflow, including SQL validation, execution, and automatic error correction.

## Key Features

- **Natural Language to SQL:** Converts English questions into SQL queries.
- **Self-Healing SQL:** Automatically attempts to repair failed SQL queries, with up to three repair attempts.
- **SQL Validation:** Uses SQLGlot to validate generated SQL.
- **Read-Only Execution:** Restricts database operations to safe read-only queries.
- **Database Metadata Intelligence:** Answers questions about tables, columns, schemas, and row counts.
- **REST API:** Provides backend functionality through FastAPI.
- **Interactive Frontend:** Uses Streamlit for user interaction.
- **Out-of-Scope Detection:** Rejects questions unrelated to the connected database.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core development |
| Groq LLM | SQL generation |
| LangGraph | Agent orchestration |
| SQLGlot | SQL validation |
| SQLite | Relational database |
| FastAPI | Backend API |
| Streamlit | Frontend |
| Pytest | Testing |

## Architecture

```text
User Question
     |
     v
Streamlit Frontend
     |
     v
FastAPI Backend
     |
     v
LangGraph Agent
     |
     v
Scope Validation
     |
     v
Groq LLM - SQL Generation
     |
     v
SQL Validation (SQLGlot)
     |
     v
Read-Only SQL Execution
     |
     +------ Success ------> Answer Generation
     |
     +------ Failure ------> SQL Repair
                                  |
                                  v
                            Retry Workflow
                                  |
                                  v
                              Final Answer
```

## Project Structure

```text
Text-to-SQL-Agent/
|
|-- api/
|-- frontend/
|-- src/
|   |-- agent_graph.py
|   |-- answer_generator.py
|   |-- database.py
|   |-- database_metadata.py
|   |-- self_healing.py
|   |-- sql_executor.py
|   |-- sql_generator.py
|   |-- create_database.py
|   |-- logger.py
|
|-- tests/
|-- data/
|-- logs/
|-- requirements.txt
|-- .gitignore
|-- README.md
```

## Local Installation

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd Text-to-SQL-Agent
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
```

Never upload your actual API key to GitHub.

### 5. Create the sample database

```bash
python -m src.create_database
```

### 6. Run the backend

```bash
uvicorn api.main:app --reload
```

### 7. Run the frontend

Open another terminal:

```bash
streamlit run frontend/app.py
```

## Example Questions

- What is the total revenue from completed orders?
- Who are the top customers by revenue?
- How many customers are in the database?
- How many tables are available?
- Show the structure of the orders table.

## Security

- SQL query validation before execution.
- Read-only database execution.
- Environment variables for API credentials.
- Sensitive files and local database files excluded through `.gitignore`.

## Future Improvements

- Support for multiple database systems.
- Improved query optimization.
- More advanced database schema understanding.
- Cloud deployment.
- Enhanced monitoring and evaluation.
