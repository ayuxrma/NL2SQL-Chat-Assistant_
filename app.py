import os
import sqlite3
import pandas as pd
import streamlit as st
from groq import Groq

DB_PATH = "school.db"

SCHEMA = """
Table: students
Columns:
- id (INTEGER, PRIMARY KEY)
- name (TEXT)
- age (INTEGER)
- marks (INTEGER)
- department (TEXT, foreign key -> departments.dept_code)

Table: departments
Columns:
- dept_code (TEXT, PRIMARY KEY)
- dept_name (TEXT)
- hod (TEXT)
- building (TEXT)

Relationship:
- students.department = departments.dept_code
"""

SYSTEM_PROMPT = f"""
You are an expert NL2SQL assistant. Your task is to generate valid SQLite queries from the provided database schema.

STRICT RULES:
1. Use ONLY the provided tables and columns.
2. Use SQLite syntax only.
3. Output ONLY the raw SQL query—no markdown fences, no explanations, no comments.
4. Generate ONLY SELECT queries.
5. If the question is out of context or beyond the schema, output: INVALID_QUERY

Schema:
{SCHEMA}
"""


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS departments (
        dept_code TEXT PRIMARY KEY,
        dept_name TEXT,
        hod TEXT,
        building TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY,
        name TEXT,
        age INTEGER,
        marks INTEGER,
        department TEXT,
        FOREIGN KEY (department) REFERENCES departments(dept_code)
    )
    """)

    cursor.execute("DELETE FROM students")
    cursor.execute("DELETE FROM departments")

    departments_data = [
        ("CSE", "Computer Science Engineering", "Dr. Sharma", "Block A"),
        ("ECE", "Electronics & Communication", "Dr. Verma", "Block B"),
        ("ME", "Mechanical Engineering", "Dr. Singh", "Block C"),
        ("CE", "Civil Engineering", "Dr. Gupta", "Block D"),
    ]

    students_data = [
        (1, "Rahul", 20, 85, "CSE"),
        (2, "Anita", 21, 92, "ECE"),
        (3, "Aman", 19, 78, "ME"),
        (4, "Sneha", 22, 88, "CSE"),
        (5, "Rohit", 20, 65, "CE"),
    ]

    cursor.executemany(
        "INSERT INTO departments (dept_code, dept_name, hod, building) VALUES (?, ?, ?, ?)",
        departments_data,
    )
    cursor.executemany(
        "INSERT INTO students (id, name, age, marks, department) VALUES (?, ?, ?, ?, ?)",
        students_data,
    )

    conn.commit()
    conn.close()


def generate_sql(question, api_key):
    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
        temperature=0,
    )
    sql = response.choices[0].message.content.strip()
    sql = sql.replace("```sql", "").replace("```", "").strip()
    return sql


def run_query(sql):
    if not sql.upper().startswith("SELECT"):
        return None, "Only SELECT queries are permitted."
    try:
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query(sql, conn)
        conn.close()
        return df, None
    except Exception as e:
        return None, str(e)


st.set_page_config(page_title="NL2SQL Chat Assistant", layout="centered")
st.title("NL2SQL Chat Assistant")
st.caption("Ask questions in plain English to query the SQLite database.")

init_db()

api_key = os.getenv("GROQ_API_KEY", "")
with st.sidebar:
    st.subheader("Configuration")
    user_key = st.text_input("Groq API Key", value=api_key, type="password")
    st.markdown("**Available Tables**")
    st.code("students(id, name, age, marks, department)\ndepartments(dept_code, dept_name, hod, building)")

question = st.text_input(
    "Enter your question:",
    placeholder="e.g., Show the student with the lowest marks along with department details",
)

if st.button("Generate & Run SQL") and question:
    if not user_key:
        st.error("Please provide your Groq API Key in the sidebar or set GROQ_API_KEY.")
    else:
        with st.spinner("Generating SQL query..."):
            sql_query = generate_sql(question, user_key)

        if sql_query == "INVALID_QUERY":
            st.warning("I'm designed to provide SQL queries for the students and departments database.")
        else:
            st.subheader("Generated SQL")
            st.code(sql_query, language="sql")

            df, error = run_query(sql_query)
            if error:
                st.error(f"Execution Error: {error}")
            else:
                st.subheader("Query Result")
                st.dataframe(df, use_container_width=True)