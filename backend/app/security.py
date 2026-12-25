import re
import sqlglot
from sqlglot import exp

class UnsafeQuery(ValueError):
    pass

BLOCKED_FUNCTIONS = {
    "read_csv", "read_csv_auto", "read_parquet", "read_json", "read_json_auto",
    "read_blob", "read_text", "glob", "load_file", "pg_read_binary_file", "http_get", "http_post", "pg_read_file", "pg_ls_dir",
    "load_extension", "install", "load", "dblink", "lo_import"
}

def validate_sql(sql: str, dialect: str, max_rows: int = 500, tables=None) -> str:
    dialect = {"postgresql": "postgres", "mariadb": "mysql", "mssql": "tsql"}.get(dialect, dialect)
    if not sql or not sql.strip():
        raise UnsafeQuery("No SQL was generated.")
    cleaned = re.sub(r"^```(?:sql)?\s*|\s*```$", "", sql.strip(), flags=re.I)
    try:
        parsed = sqlglot.parse(cleaned, read=dialect)
    except Exception as exc:
        raise UnsafeQuery(f"SQL parsing failed: {exc}") from exc
    if len(parsed) != 1 or parsed[0] is None:
        raise UnsafeQuery("Only one SQL statement is permitted.")
    tree = parsed[0]
    if not isinstance(tree, (exp.Select, exp.Union)):
        raise UnsafeQuery("Only read-only SELECT queries are permitted.")
    if tree.args.get("into") is not None:
        raise UnsafeQuery("SELECT INTO is not permitted.")
    if tables is not None:
        allowed = {t.lower() for t in tables} | {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
        for t in tree.find_all(exp.Table):
            if t.name.lower() not in allowed or t.db.lower() not in ("", "main", "public"):
                raise UnsafeQuery(f"Table or source not permitted: {t.sql()}")
    for node in tree.walk():
        if isinstance(node, exp.Func) and (node.name if isinstance(node, exp.Anonymous) else node.sql_name()).lower() in BLOCKED_FUNCTIONS:
            raise UnsafeQuery(f"Function {node.sql_name()} is blocked.")
        if isinstance(node, exp.Command):
            raise UnsafeQuery("Database commands are not permitted.")
    limit = tree.args.get("limit")
    if limit is None:
        tree = tree.limit(max_rows)
    else:
        try:
            requested = int(limit.expression.this)
        except Exception:
            requested = max_rows + 1
        if requested > max_rows:
            tree = tree.limit(max_rows)
    return tree.sql(dialect=dialect)
