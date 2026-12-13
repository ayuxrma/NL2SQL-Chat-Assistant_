# NL2SQL Chat Assistant

An AI-powered Natural Language to SQL (NL2SQL) assistant built with Python, SQLite, Groq API, and Streamlit. Users can ask questions in plain English, translate them into schema-aware SQLite `SELECT` queries, and view live query results.

## Key Features

- **Natural Language to SQLite Translation:** Converts plain English questions into executable SQLite queries using Groq LLM inference.
- **Schema-Enforced Prompting:** Restricts generation strictly to the `students` and `departments` relational schema.
- **Read-Only Safety Guard:** Validates that generated queries are strictly `SELECT` statements before execution.
- **Interactive Streamlit Web UI & Notebook:** Includes both a web application (`app.py`) and an interactive Jupyter/Colab notebook (`NL2SQL.ipynb`).

## Project Structure

```text
├── app.py              # Streamlit web application
├── NL2SQL.ipynb        # Interactive Jupyter/Colab notebook
├── requirements.txt    # Python dependencies
├── .gitignore          # Ignored local/environment files
└── README.md           # Project documentation
```

## Database Schema

- **`students`**: `id` (PK), `name`, `age`, `marks`, `department` (FK -> `departments.dept_code`)
- **`departments`**: `dept_code` (PK), `dept_name`, `hod`, `building`

## Setup & Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/iusharmaa/NL2SQL-Chat-Assistant.git
   cd NL2SQL-Chat-Assistant
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set your Groq API key**
   ```bash
   export GROQ_API_KEY="your_groq_api_key_here"
   ```
   *(On Windows PowerShell: `$env:GROQ_API_KEY="your_groq_api_key_here"`)*

4. **Run the Streamlit application**
   ```bash
   streamlit run app.py
   ```

## Tech Stack

- **Language:** Python
- **Database:** SQLite3
- **LLM API:** Groq (`openai/gpt-oss-20b`)
- **Frontend & Data Handling:** Streamlit, Pandas
