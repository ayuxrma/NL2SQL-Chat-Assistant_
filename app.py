import os
import re
import time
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
    page_icon="🗄️",
    layout="wide",
    initial_sidebar_state="expanded"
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
                (4, "AI", "Dr. Mehta")
            ]
        )
    cursor.execute("SELECT COUNT(*) FROM students")
    if cursor.fetchone()[0] == 0:
        cursor.executemany(
            "INSERT INTO students (id, name, age, marks, department) VALUES (?, ?, ?, ?, ?)",
            [
                (1, "Rahul", 20, 85, "CSE"),
                (2, "Anita", 21, 92, "ECE"),
                (3, "Vikram", 22, 78, "ME"),
                (4, "Priya", 20, 88, "AI"),
                (5, "Rohan", 21, 67, "CSE"),
                (6, "Sneha", 19, 91, "AI"),
                (7, "Karan", 22, 74, "ECE"),
                (8, "Neha", 20, 89, "CSE")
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

def get_schema_details():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    tables = cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
    ).fetchall()
    schema_info = {}
    for (table_name,) in tables:
        cols = cursor.execute(f"PRAGMA table_info({table_name});").fetchall()
        count = cursor.execute(f"SELECT COUNT(*) FROM {table_name};").fetchone()[0]
        schema_info[table_name] = {
            "columns": [(col[1], col[2], bool(col[5])) for col in cols],
            "row_count": count
        }
    conn.close()
    return schema_info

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

def generate_sql(question, schema_info, api_key):
    schema_lines = []
    for table, meta in schema_info.items():
        cols = ", ".join([f"{c[0]} ({c[1]})" for c in meta["columns"]])
        schema_lines.append(f"- {table}: {cols}")
    schema_text = "\n".join(schema_lines)

    system_prompt = (
        "You are an expert SQLite query generator. Convert the user's plain English question into a single valid SQLite SELECT query.\n"
        f"Database Schema:\n{schema_text}\n\n"
        "Rules:\n"
        "1. Return ONLY the raw SQL query with no markdown fences, backticks, or explanations.\n"
        "2. Only generate read-only SELECT statements.\n"
        "3. Join students.department = departments.dept_name if HOD or department details are requested.\n"
        "4. If the question cannot be answered from this schema or asks to modify data, return exactly: INVALID_QUERY"
    )

    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question}
        ],
        temperature=0
    )
    raw = response.choices[0].message.content.strip()
    raw = re.sub(r"^```sql\s*|\s*```$", "", raw, flags=re.IGNORECASE).strip()
    return raw

def run_query(sql_query):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(sql_query, conn)
    conn.close()
    return df

init_db()

if "history" not in st.session_state:
    st.session_state.history = []
if "question_input" not in st.session_state:
    st.session_state.question_input = ""

schema_info = get_schema_details()
api_key = get_api_key()

with st.sidebar:
    st.title("🗄️ Schema & Controls")
    if api_key:
        st.success("Groq API Connected", icon="✅")
    else:
        api_key = st.text_input("Enter Groq API Key", type="password", placeholder="gsk_...")

    st.divider()
    st.subheader("Live Database Schema")
    for table, meta in schema_info.items():
        with st.expander(f"📋 {table} ({meta['row_count']} rows)", expanded=True):
            for col_name, col_type, is_pk in meta["columns"]:
                badge = " 🔑" if is_pk else ""
                st.markdown(f"- `{col_name}` *({col_type})*{badge}")

    st.divider()
    st.subheader("Quick Sample Prompts")
    samples = [
        "Show all students with marks above 85",
        "Average marks per department",
        "Highest marks student with their department HOD",
        "Count of students in each department",
        "Top 3 students ordered by marks descending"
    ]
    for sample in samples:
        if st.button(sample, use_container_width=True):
            st.session_state.question_input = sample

st.title("NL2SQL Chat Assistant")
st.caption("Ask plain-English analytical questions to generate, validate, and execute read-only SQLite queries.")

conn = sqlite3.connect(DB_PATH)
stats_df = pd.read_sql_query(
    "SELECT COUNT(*) AS total, ROUND(AVG(marks), 1) AS avg_marks, MAX(marks) AS top_marks, COUNT(DISTINCT department) AS depts FROM students",
    conn
)
conn.close()

m1, m2, m3, m4 = st.columns(4)
m1.metric("Total Students", int(stats_df["total"][0]))
m2.metric("Average Marks", f"{stats_df['avg_marks'][0]}%")
m3.metric("Highest Score", int(stats_df["top_marks"][0]))
m4.metric("Departments", int(stats_df["depts"][0]))

st.divider()

tab_query, tab_explorer, tab_history = st.tabs(["💬 Query Assistant", "📊 Database Explorer", "🕒 Session History"])

with tab_query:
    with st.form("nl2sql_form", clear_on_submit=False):
        question = st.text_input(
            "Enter your question in plain English:",
            value=st.session_state.question_input,
            placeholder="e.g., Show average marks by department along with HOD name"
        )
        col_btn1, col_btn2 = st.columns([1, 5])
        with col_btn1:
            submitted = st.form_submit_button("Generate & Run", type="primary", use_container_width=True)

    if submitted:
        st.session_state.question_input = question
        if not question.strip():
            st.warning("Please enter a question before running.")
        elif not api_key:
            st.error("Missing Groq API key. Add GROQ_API_KEY in Secrets or enter it in the sidebar.")
        else:
            with st.spinner("Translating question to SQLite query..."):
                start_time = time.perf_counter()
                try:
                    sql_query = generate_sql(question, schema_info, api_key)
                    if sql_query == "INVALID_QUERY" or not is_safe_select(sql_query):
                        st.error("Blocked or unsupported request. Only read-only SELECT queries matching the school schema are permitted.")
                    else:
                        result_df = run_query(sql_query)
                        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 1)

                        st.session_state.history.insert(0, {
                            "question": question,
                            "sql": sql_query,
                            "rows": len(result_df),
                            "time_ms": elapsed_ms
                        })

                        st.subheader("Generated SQL")
                        st.code(sql_query, language="sql")

                        r1, r2, r3 = st.columns([1, 1, 2])
                        r1.metric("Rows Returned", len(result_df))
                        r2.metric("Execution Time", f"{elapsed_ms} ms")
                        with r3:
                            csv_data = result_df.to_csv(index=False).encode("utf-8")
                            st.download_button(
                                "⬇️ Download Results (CSV)",
                                data=csv_data,
                                file_name="query_results.csv",
                                mime="text/csv",
                                use_container_width=True
                            )

                        st.subheader("Query Result")
                        if result_df.empty:
                            st.info("Query executed successfully, but returned 0 rows.")
                        else:
                            st.dataframe(result_df, use_container_width=True, hide_index=True)

                            numeric_cols = result_df.select_dtypes(include=["number"]).columns.tolist()
                            non_numeric_cols = [c for c in result_df.columns if c not in numeric_cols and c.lower() != "id"]
                            if len(result_df) > 1 and numeric_cols and non_numeric_cols:
                                with st.expander("📈 Visual Chart View", expanded=True):
                                    chart_df = result_df.set_index(non_numeric_cols[0])[numeric_cols]
                                    st.bar_chart(chart_df)
                except Exception as exc:
                    st.error(f"Query execution error: {exc}")

with tab_explorer:
    st.subheader("Inspect Live SQLite Tables")
    selected_table = st.selectbox("Select table to inspect:", list(schema_info.keys()))
    preview_df = run_query(f"SELECT * FROM {selected_table};")
    st.dataframe(preview_df, use_container_width=True, hide_index=True)

with tab_history:
    st.subheader("Queries Run in This Session")
    if not st.session_state.history:
        st.info("No queries executed yet. Run a question in the Query Assistant tab.")
    else:
        if st.button("Clear History"):
            st.session_state.history = []
            st.rerun()
        for idx, item in enumerate(st.session_state.history, start=1):
            with st.expander(f"#{idx} — {item['question']} ({item['rows']} rows • {item['time_ms']} ms)"):
                st.code(item["sql"], language="sql")
