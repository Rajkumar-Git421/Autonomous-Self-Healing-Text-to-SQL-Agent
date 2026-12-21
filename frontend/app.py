
import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000/ask"

st.set_page_config(
    page_title="Text-to-SQL AI Agent",
    layout="wide",
)

st.title("Self-Healing Text-to-SQL Agent")
st.write(
    "Ask questions about company customers, orders, "
    "products, sales, and revenue."
)

question = st.text_input(
    "Enter your question",
    placeholder="What is the total revenue from completed orders?",
)

if st.button("Ask AI", type="primary"):
    if not question.strip():
        st.warning("Please enter a question.")

    else:
        try:
            with st.spinner("Agent is processing your question..."):
                response = requests.post(
                    API_URL,
                    json={"question": question},
                    timeout=120,
                )

            if response.status_code == 200:
                data = response.json()

                st.subheader("Answer")
                if data.get("answer"):
                    st.success(data["answer"])
                elif data.get("error"):
                    st.warning(data["error"])
                else:
                    st.info("No answer was returned.")

                st.subheader("Generated SQL")
                if data.get("sql"):
                    st.code(data["sql"], language="sql")
                else:
                    st.info("No SQL query was generated.")

                st.subheader("Query Results")
                results = data.get("results")

                if results is not None and len(results) > 0:
                    st.dataframe(results, use_container_width=True)
                elif results is not None:
                    st.info("The query returned no rows.")

                st.metric(
                    "Repair Attempts",
                    data.get("repair_attempts", 0),
                )

                if data.get("error"):
                    st.warning(f"Agent message: {data['error']}")

            else:
                st.error(
                    f"API returned status code {response.status_code}."
                )

        except requests.exceptions.ConnectionError:
            st.error(
                "Cannot connect to FastAPI. "
                "Please start the backend first."
            )

        except requests.exceptions.Timeout:
            st.error(
                "The request timed out. Check the backend and try again."
            )

        except requests.exceptions.RequestException:
            st.error("A network error occurred while contacting the API.")
