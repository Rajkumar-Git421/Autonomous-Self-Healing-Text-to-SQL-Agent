
from typing import Any, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.agent_graph import app as text_to_sql_agent
from src.answer_generator import generate_answer
from src.logger import logger


# ==================================================
# 1. FASTAPI APPLICATION
# ==================================================

app = FastAPI(
    title="Autonomous Self-Healing Text-to-SQL Agent API",
    description=(
        "An intelligent database assistant that supports "
        "database metadata analysis, natural-language SQL "
        "generation, query execution, and automatic SQL repair."
    ),
    version="2.0.0",
)


# ==================================================
# 2. REQUEST AND RESPONSE SCHEMAS
# ==================================================

class QuestionRequest(BaseModel):

    question: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="A natural-language question about the company database.",
    )


class QueryResponse(BaseModel):

    question: str

    intent: Optional[str] = None

    sql: Optional[str] = None

    results: Optional[list[dict[str, Any]]] = None

    answer: Optional[str] = None

    metadata_answer: Optional[str] = None

    error: Optional[str] = None

    repair_attempts: int = 0


# ==================================================
# 3. HEALTH ENDPOINT
# ==================================================

@app.get("/")
def home():

    logger.info("Health endpoint accessed")

    return {
        "message": (
            "Autonomous Self-Healing Text-to-SQL "
            "Agent API is running."
        ),
        "status": "healthy",
        "version": "2.0.0",
    }


# ==================================================
# 4. ASK ENDPOINT
# ==================================================

@app.post("/ask", response_model=QueryResponse)
def ask_question(request: QuestionRequest):

    question = request.question.strip()

    logger.info("Received a database question")

    # Validate empty question
    if not question:

        logger.warning("Empty question received")

        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty.",
        )

    # Initial LangGraph state
    initial_state = {

        "question": question,

        "sql": None,

        "results": None,

        "error": None,

        "attempts": 0,

        "is_in_scope": None,

        "intent": None,

        "metadata_answer": None,

    }

    try:

        # ------------------------------------------
        # INVOKE LANGGRAPH AGENT
        # ------------------------------------------

        logger.info("Invoking Autonomous Text-to-SQL Agent")

        final_state = text_to_sql_agent.invoke(

            initial_state,

            config={"recursion_limit": 15},

        )

        # ------------------------------------------
        # EXTRACT AGENT RESPONSE
        # ------------------------------------------

        intent = final_state.get("intent")

        sql = final_state.get("sql")

        results = final_state.get("results")

        error = final_state.get("error")

        metadata_answer = final_state.get("metadata_answer")

        answer = None

        # ------------------------------------------
        # METADATA RESPONSE
        # ------------------------------------------

        if intent == "metadata" and error is None:

            logger.info(
                "Database metadata question processed successfully"
            )

            answer = metadata_answer

        # ------------------------------------------
        # TEXT-TO-SQL RESPONSE
        # ------------------------------------------

        elif intent == "sql" and error is None and sql and results is not None:

            try:

                logger.info(
                    "Generating natural-language SQL answer"
                )

                answer = generate_answer(

                    question=question,

                    sql=sql,

                    results=results,

                )

                logger.info(
                    "Natural-language answer generated successfully"
                )

            except Exception:

                logger.exception(
                    "Natural-language answer generation failed"
                )

                answer = (
                    "The SQL query executed successfully. "
                    "Please refer to the structured results."
                )

        # ------------------------------------------
        # OUT-OF-SCOPE / ERROR RESPONSE
        # ------------------------------------------

        if error is not None:

            logger.warning(
                "Agent request completed with an error"
            )

        else:

            logger.info(
                "Agent request completed successfully"
            )

        # ------------------------------------------
        # RETURN RESPONSE
        # ------------------------------------------

        return QueryResponse(

            question=question,

            intent=intent,

            sql=sql,

            results=results,

            answer=answer,

            metadata_answer=metadata_answer,

            error=error,

            repair_attempts=final_state.get(
                "attempts", 0
            ),

        )

    # ----------------------------------------------
    # HANDLE UNEXPECTED ERRORS
    # ----------------------------------------------

    except HTTPException:

        raise

    except Exception as exc:

        logger.exception(
            "Unexpected error while processing the request"
        )

        raise HTTPException(

            status_code=500,

            detail="The agent could not process the question.",

        ) from exc
