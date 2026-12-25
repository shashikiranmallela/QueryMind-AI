"""Dashboard built from fixed SQL: no LLM, no assumed business rules."""
import json, re
from .database import registry

def q(name): return '"' + name.replace('"', '""') + '"'

def build(cid, table="", category="", start="", end=""):
    item = registry.get(cid)
    if item["kind"] != "duckdb":
        raise ValueError("the dashboard currently supports uploaded files only")
    tables = registry.describe(cid)["tables"]
    table = table if table in tables else tables[0]
    cols = [c for c in registry.schema(cid) if c["table"] == table]
    db = item["engine"].cursor()
    run = lambda sql, p=(): json.loads(db.execute(sql, list(p)).df().to_json(orient="records", date_format="iso"))
    num = next((c["column"] for c in cols if re.search("revenue|sales|amount|total", c["column"], re.I)
                and re.search("INT|DOUBLE|FLOAT|DECIMAL", c["type"])), None)
    date = next((c["column"] for c in cols if "date" in c["column"].lower()), None)
    cat = next((c["column"] for c in cols if c["type"] == "VARCHAR" and c["column"] != date
                and 1 < db.execute(f"SELECT count(DISTINCT {q(c['column'])}) FROM {q(table)}").fetchone()[0] <= 25), None)
    where, p = [], []
    if cat and category:
        where.append(f"{q(cat)} = ?"); p.append(category)
    for op, v in ((">=", start), ("<=", end)):
        if date and v:
            where.append(f"TRY_CAST({q(date)} AS DATE) {op} CAST(? AS DATE)"); p.append(v)
    w = " WHERE " + " AND ".join(where) if where else ""
    agg = f"SUM({q(num)})" if num else "COUNT(*)"
    cards = [("Rows", "COUNT(*)")] + ([(f"Total {num}", f"SUM({q(num)})"), (f"Average {num}", f"AVG({q(num)})")] if num else [])
    kpis = []
    for label, expr in cards:
        sql = f"SELECT {expr} AS v FROM {q(table)}{w}"
        kpis.append({"label": label, "value": run(sql, p)[0]["v"], "sql": sql})
    charts = []
    if date:
        cond = f"{w + ' AND' if w else ' WHERE'} TRY_CAST({q(date)} AS DATE) IS NOT NULL"
        sql = f"SELECT strftime(TRY_CAST({q(date)} AS DATE), '%Y-%m') AS x, {agg} AS y FROM {q(table)}{cond} GROUP BY 1 ORDER BY 1"
        charts.append({"type": "line", "title": f"{num or 'Rows'} by month", "data": run(sql, p), "sql": sql})
    if cat:
        sql = f"SELECT {q(cat)} AS x, {agg} AS y FROM {q(table)}{w} GROUP BY 1 ORDER BY 2 DESC LIMIT 10"
        charts.append({"type": "bar", "title": f"{num or 'Rows'} by {cat}", "data": run(sql, p), "sql": sql})
    options = [r["x"] for r in run(f"SELECT DISTINCT {q(cat)} AS x FROM {q(table)} WHERE {q(cat)} IS NOT NULL ORDER BY 1")] if cat else []
    return {"table": table, "category": cat, "date": date, "options": options, "kpis": kpis, "charts": charts}
