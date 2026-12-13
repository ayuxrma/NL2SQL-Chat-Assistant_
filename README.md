# NL2SQL Chat Assistant

An AI-powered Natural Language to SQL (`NL2SQL`) chat assistant built with Python, SQLite, Groq API, and Streamlit. Users can inspect the live relational schema, ask analytical questions in plain English, generate schema-aware SQLite `SELECT` queries, view plain-English summaries, and explore query results interactively.

**Live Demo:** [NL2SQL Chat Assistant on Streamlit](https://nl2sql-chat-assistant-7fpambg4kf5qbd7qzupkod.streamlit.app)

---

## Key Features

- **Natural Language to SQLite Translation:** Converts plain-English questions into valid SQLite `SELECT` queries using Groq (`openai/gpt-oss-20b`) inference.
- **Automated Plain-English Summaries:** Generates a clear one-sentence explanation alongside the raw SQL and tabular results for every query.
- **Live Schema & Dataset Explorer:** Displays the `students` and `departments` tables directly in the interface so users can inspect available columns and sample records before querying.
- **Read-Only Safety Guardrails:** Validates generated SQL statements to permit only read-only `SELECT` queries and blocks destructive or schema-altering commands (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `PRAGMA`, multi-statement injections).
- **Interactive Chat Interface:** Maintains conversational query history within the session with syntax-highlighted SQL blocks and structured dataframes.
- **Notebook & Web App Support:** Includes both the Streamlit web application (`app.py`) and an interactive Jupyter/Colab notebook (`NLP2SQL.ipynb`).

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | Streamlit |
| **Backend** | Python |
| **Database** | SQLite (`school.db`) |
| **LLM Inference** | Groq API (`openai/gpt-oss-20b`) |
| **Data Processing** | Pandas |

---

## Database Schema

The application initializes a local SQLite database (`school.db`) with two relational tables:

- **`students`**: `id` (INTEGER, Primary Key), `name` (TEXT), `age` (INTEGER), `marks` (INTEGER), `department` (TEXT)
- **`departments`**: `dept_id` (INTEGER, Primary Key), `dept_name` (TEXT), `hod` (TEXT)

---

## Project Structure

```text
NL2SQL-Chat-Assistant/
├── app.py              # Streamlit web application with chat UI and SQL safety guardrails
├── NLP2SQL.ipynb       # Interactive Jupyter/Colab notebook workflow
├── requirements.txt    # Python dependencies
├── .gitignore          # Ignored local environment and cache files
└── README.md           # Project documentation
