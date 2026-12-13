import os
import re
import sqlite3
import pandas as pd
import streamlit as st
from groq import Groq

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

st.set_page_config(
    page_title="NL2SQL Chat Assistant",
    page_icon="🤖",
    layout="wide"
)

DB_PATH = "school.db"
MODEL_NAME = "openai/gpt-oss-20b"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS departments (
            dept_id INTEGER PRIMARY KEY,
            dept_name TEXT NOT NULL,
            hod TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            age INTEGER,
            marks INTEGER,
            department TEXT
        )
    """)
    cursor.execute("SELECT COUNT(*) FROM departments")
    if cursor.fetchone()[0] == 0:
        cursor.executemany(
            "INSERT INTO departments (dept_id, dept_name, hod) VALUES (?, ?, ?)",
            [
                (1, "CSE", "Dr. Sharma"),
                (2, "ECE", "Dr. Verma"),
                (3, "ME", "Dr. Singh"),
                (4, "CE", "Dr. Gupta")
            ]
        )
    cursor.execute("SELECT COUNT(*) FROM students")
    if cursor.fetchone()[0] == 0:
        cursor.executemany(
            "INSERT INTO students (id, name, age, marks, department) VALUES (?, ?, ?, ?, ?)",
            [
                (1, "Rahul", 20, 85, "CSE"),
                (2, "Anita", 21, 92, "ECE"),
                (3, "Aman", 22, 78, "ME"),
                (4, "Sneha", 20, 91, "CSE"),
                (5, "Rohit", 21, 74, "CE")
            ]
        )
    conn.commit()
    conn.close()

def get_api_key():
    key = os.getenv("GROQ_API_KEY")
    if not key:
        try:
            key = st.secrets.get("GROQ_API_KEY")
        except Exception:
            key = None
    return key

def get_schema_text():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    tables = cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
    ).fetchall()
    lines = []
    for (table_name,) in tables:
        cols = cursor.execute(f"PRAGMA table_info({table_name});").fetchall()
        col_str = ", ".join([f"{c[1]} ({c[2]})" for c in cols])
        lines.append(f"- {table_name}: {col_str}")
    conn.close()
    return "\n".join(lines)

def is_safe_select(sql_query):
    cleaned = sql_query.strip().rstrip(";").strip()
    if not cleaned.upper().startswith("SELECT"):
        return False
    forbidden = r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|ATTACH|DETACH|PRAGMA)\b"
    if re.search(forbidden, cleaned, re.IGNORECASE):
        return False
    if ";" in cleaned:
        return False
    return True

def generate_sql_and_summary(question, schema_text, api_key):
    client = Groq(api_key=api_key)
    sql_prompt = (
        "Convert the user's plain English question into a single read-only SQLite SELECT query.\n"
        f"Schema:\n{schema_text}\n"
        "Rules:\n"
        "1. Return ONLY the raw SQL query with no markdown fences, backticks, or explanations.\n"
        "2. Join students.department = departments.dept_name if HOD or department details are requested.\n"
        "3. If the question asks to modify data or is unrelated to the schema, return exactly: INVALID_QUERY"
    )
    sql_res = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": sql_prompt},
            {"role": "user", "content": question}
        ],
        temperature=0
    )
    sql_query = sql_res.choices[0].message.content.strip()
    sql_query = re.sub(r"^```sql\s*|\s*```$", "", sql_query, flags=re.IGNORECASE).strip()

    if sql_query == "INVALID_QUERY" or not is_safe_select(sql_query):
        return sql_query, "", pd.DataFrame()

    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(sql_query, conn)
    conn.close()

    sum_prompt = "Write a concise, natural one-sentence plain-English summary of the SQL query result answering the user's question."
    sum_res = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": sum_prompt},
            {"role": "user", "content": f"Question: {question}\nSQL: {sql_query}\nResult:\n{df.to_string(index=False)}"}
        ],
        temperature=0.2
    )
    summary = sum_res.choices[0].message.content.strip()
    return sql_query, summary, df

init_db()

if "messages" not in st.session_state:
    st.session_state.messages = []

st.title("🤖 NL2SQL Chat Assistant")

api_key = get_api_key()
if not api_key:
    api_key = st.text_input("Groq API Key", type="password", placeholder="gsk_...")

with st.expander("📊 View Database Dataset (`students` & `departments`)", expanded=True):
    col1, col2 = st.columns(2)
    conn = sqlite3.connect(DB_PATH)
    with col1:
        st.caption("students table")
        st.dataframe(pd.read_sql_query("SELECT * FROM students;", conn), use_container_width=True, hide_index=True)
    with col2:
        st.caption("departments table")
        st.dataframe(pd.read_sql_query("SELECT * FROM departments;", conn), use_container_width=True, hide_index=True)
    conn.close()

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg["role"] == "user":
            st.markdown(msg["content"])
        else:
            st.markdown("**📝 Summary**")
            st.success(msg["summary"])
            st.markdown("**💻 Generated SQL**")
            st.code(msg["sql"], language="sql")
            st.markdown("**📊 Result Table**")
            st.dataframe(msg["df"], use_container_width=True, hide_index=True)

prompt = st.chat_input("Ask a question about the database...")

if prompt:
    if not api_key:
        st.warning("Please configure GROQ_API_KEY in Streamlit Secrets or enter it above.")
    else:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Generating SQL and analyzing results..."):
                try:
                    schema_text = get_schema_text()
                    sql_query, summary, result_df = generate_sql_and_summary(prompt, schema_text, api_key)
                    if sql_query == "INVALID_QUERY" or not is_safe_select(sql_query):
                        st.error("Blocked or unsupported query. Only read-only SELECT statements matching the schema are allowed.")
                    else:
                        st.markdown("**📝 Summary**")
                        st.success(summary)

                        st.markdown("**💻 Generated SQL**")
                        st.code(sql_query, language="sql")

                        st.markdown("**📊 Result Table**")
                        st.dataframe(result_df, use_container_width=True, hide_index=True)

                        st.session_state.messages.append({
                            "role": "assistant",
                            "summary": summary,
                            "sql": sql_query,
                            "df": result_df
                        })
                except Exception as exc:
                    st.error(f"Error: {exc}")
