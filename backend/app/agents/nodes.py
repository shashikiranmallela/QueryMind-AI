import re
from .state import AgentState
from ..llm import complete
from ..database import registry
from ..security import validate_sql

def extract_sql(value):
    value = value.strip()
    match = re.search(r"```(?:sql)?\s*(.*?)```", value, flags=re.I | re.S)
    return match.group(1).strip() if match else value

def planner(state: AgentState):
    prompt = f"""Plan a database analysis. Identify metrics, dimensions, filters, date ranges and likely tables.
Do not write SQL. Question: {state['question']}
Schema: {state['relevant_schema']}"""
    plan = complete([{"role": "user", "content": prompt}])
    return {"plan": plan, "trace": state.get("trace", []) + ["Planner: analysis plan created"]}

def generator(state: AgentState):
    prompt = f"""Generate exactly one SQL SELECT query for the question.
Use only the schema. Never invent tables or columns. Use explicit joins and aliases.
No writes, DDL, multiple statements, external functions or SELECT INTO.
Dialect: {state['dialect']}
Schema: {state['relevant_schema']}
Plan: {state.get('plan','')}
Conversation: {state.get('history','')[-4000:]}
Question: {state['question']}
Add no filter the question or a listed business rule does not ask for. Filter only on values listed under ACTUAL COLUMN VALUES when the column is listed.
Return SQL only."""
    sql = extract_sql(complete([{"role": "user", "content": prompt}]))
    return {"sql": sql, "error": "", "trace": state.get("trace", []) + ["SQL Generator: query drafted"]}

def validator(state: AgentState):
    try:
        sql = validate_sql(state.get("sql", ""), state["dialect"],
                           tables=registry.describe(state["connection_id"])["tables"])
        return {"sql": sql, "error": "", "trace": state.get("trace", []) + ["Validator: read-only policy passed"]}
    except Exception as exc:
        return {"error": str(exc), "trace": state.get("trace", []) + ["Validator: query rejected"]}

def executor(state: AgentState):
    try:
        df = registry.execute(state["connection_id"], state["sql"])
        if df.empty and not state.get("attempts") and " where " in f" {' '.join(state['sql'].split()).lower()} ":
            return {"dataframe": df, "error": "Query returned no rows. Check the filters against the real values; keep filters the user asked for.",
                    "trace": state.get("trace", []) + ["Executor: empty result, checking filters"]}
        return {"dataframe": df, "error": "", "trace": state.get("trace", []) + ["Executor: database query completed"]}
    except Exception as exc:
        return {"error": str(exc)[:1000], "trace": state.get("trace", []) + ["Executor: database returned an error"]}

def repair(state: AgentState):
    prompt = f"""Repair this query. Return one SELECT statement only.
Dialect: {state['dialect']}
Schema: {state['relevant_schema']}
Question: {state['question']}
Previous SQL: {state.get('sql','')}
Error: {state.get('error','')}
Do not invent schema elements.
Add no filter the question or a listed business rule does not ask for. Filter only on values listed under ACTUAL COLUMN VALUES when the column is listed."""
    try:
        sql = extract_sql(complete([{"role": "user", "content": prompt}]))
        return {"sql": sql, "attempts": state.get("attempts", 0) + 1,
                "trace": state.get("trace", []) + ["Repair Agent: attempted correction"]}
    except Exception as exc:
        return {"attempts": 99, "error": f"Repair failed: {exc}"}

def analyst(state: AgentState):
    df = state.get("dataframe")
    if df is None:
        return {"answer": "I could not safely complete this query. " + state.get("error", ""),
                "insights": []}
    if df.empty:
        return {"answer": "The query succeeded but returned no matching rows.",
                "insights": ["Try widening the date range or removing a filter."]}
    prompt = f"""Answer the question using only these database results. Do not invent facts.
Question: {state['question']}
Rows returned: {len(df)}
SQL used: {state.get('sql','')}
Result preview:
{df.head(40).to_csv(index=False)}
Give a direct answer and up to three evidence-based insights. End with one line starting "Assumptions:" naming the filters and choices in the SQL."""
    try:
        answer = complete([{"role": "user", "content": prompt}])
    except Exception:
        answer = f"The query succeeded and returned {len(df)} rows. Review the result table."
    insights = []
    return {"answer": answer, "insights": insights,
            "trace": state.get("trace", []) + ["Analyst: summarized database-backed results"]}

def visualizer(state: AgentState):
    df = state.get("dataframe")
    if df is None or df.empty or len(df.columns) < 2:
        return {"chart": None}
    numeric = list(df.select_dtypes(include="number").columns)
    categorical = [c for c in df.columns if c not in numeric]
    if numeric and categorical:
        return {"chart": {"type": "bar", "x": categorical[0], "y": numeric[0],
                          "title": f"{numeric[0]} by {categorical[0]}"},
                "trace": state.get("trace", []) + ["Visualization Agent: recommended bar chart"]}
    return {"chart": None}
