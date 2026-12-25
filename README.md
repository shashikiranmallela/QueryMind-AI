# QueryMind AI — Advanced Autonomous Data Analyst

Full-stack portfolio application: natural-language questions → schema-aware SQL → guarded execution → grounded answers and chart suggestions.

## Stack
- React + TypeScript + Vite
- FastAPI + Python
- LangGraph multi-step workflow
- Groq or Gemini
- SQLAlchemy, DuckDB, Pandas
- SQLGlot SQL parsing and read-only policy
- Recharts visualizations

## Agent workflow
Planner → SQL Generator → SQL Validator → SQL Executor → bounded Repair loop → Data Analyst → Visualization recommender.

The LLM drafts SQL and summarizes results. The database executes the query and computes the actual answer.

## Run locally
Requirements: Python 3.11+ and Node.js 20+.

### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env
# macOS/Linux: cp .env.example .env
```
Edit `backend/.env` and add `GROQ_API_KEY` or `GEMINI_API_KEY`.
```bash
uvicorn app.main:app --reload --port 8000
```
API docs: http://localhost:8000/docs

### Frontend
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173. Optional `frontend/.env`: `VITE_API_URL=http://localhost:8000/api`.

## Data sources
Upload CSV, XLSX, XLS, JSON or Parquet into a temporary DuckDB database, or connect a SQLAlchemy URL:
```text
sqlite:///./analytics.db
postgresql+psycopg://readonly_user:password@localhost:5432/analytics
mysql+pymysql://readonly_user:password@localhost:3306/analytics
```
Always use dedicated read-only database credentials. Never use an administrator account.

## Tests
```bash
cd backend
pytest -q
```

## Current limitations — read before deployment
- Connection registry and chat memory are in process memory; restarts clear them.
- No complete authentication, user/tenant isolation, durable conversation store or encrypted secret vault yet.
- Schema retrieval currently uses lexical ranking, not vector embeddings. It is a lightweight retrieval step, not semantic vector RAG.
- SQL parsing is defense in depth, not a substitute for read-only database permissions, network isolation and database-side statement timeouts.
- Timeouts are not enforced uniformly across all database engines.
- Add authentication, authorization, rate limiting, audit logs, per-user secret storage, query timeout controls and prompt-injection tests before internet deployment.
- Dashboard/history navigation is a UI placeholder; the main chat, upload/connect, SQL, results and trace views are implemented.

## Resume description — use only after implementing and testing
**QueryMind AI — Autonomous Text-to-SQL Data Analyst | React, FastAPI, Python, LangGraph, Groq/Gemini, SQLAlchemy, SQLGlot**
- Built a full-stack conversational analytics application that converts natural-language questions into schema-aware SQL and database-backed answers.
- Orchestrated planning, SQL generation, validation, bounded self-correction and result summarization using LangGraph.
- Integrated relational databases and file uploads with read-only SQL guardrails, result tables, chart recommendations and CSV exports.
- Developed a React/TypeScript interface and FastAPI services for interactive querying and multi-step agent execution.

Only add measured benchmark results after running a documented evaluation set.

## Version 2.1
- Table allowlist and disabled DuckDB file access for uploaded data
- PostgreSQL dialect fix, TF-IDF schema retrieval, SQLite conversation memory
- Execution-accuracy benchmark: `python evals/benchmark.py` (needs an API key)
- Tests: `python -m unittest discover -s backend/tests -p "test_core.py" -v`

Where this differs from the text above, this section is current. Run locally only: there is no login, and anyone who can reach the API can connect databases.

## Version 2.2
Semantic schema retrieval (bge-small embeddings, in memory) with foreign-key expansion. Used when a database has more than 6 tables; falls back to TF-IDF. The model downloads on first use.

## Version 2.3
Business-rule RAG from `backend/glossary.md`. Compare `python evals/benchmark.py` with `python evals/benchmark.py --no-rules`.

## v2.4
- Each user enters a Groq or Gemini key under **API key** (memory only). For public deployments leave GROQ_API_KEY and GEMINI_API_KEY empty in backend/.env, and serve over HTTPS.
- Dashboard uses fixed SQL on uploaded files; it applies only the filters you choose.
- Values of low-cardinality text columns are sent to the AI provider to prevent invented filters. Do not upload sensitive data.
