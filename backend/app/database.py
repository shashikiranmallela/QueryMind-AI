import io, re
from pathlib import Path
from uuid import uuid4
import pandas as pd
from sqlalchemy import create_engine, inspect, text

class DatabaseRegistry:
    def __init__(self):
        self._connections = {}

    def connect_url(self, name, url):
        if not url or "://" not in url:
            raise ValueError("Provide a valid SQLAlchemy database URL.")
        engine = create_engine(url, pool_pre_ping=True, future=True)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        cid = str(uuid4())
        self._connections[cid] = {"name": name, "engine": engine, "kind": "sqlalchemy"}
        return self.describe(cid)

    def connect_frames(self, name, frames):
        import duckdb
        conn = duckdb.connect(":memory:")
        used = set()
        for raw_name, df in frames.items():
            table = re.sub(r"[^a-zA-Z0-9_]", "_", Path(raw_name).stem).lower() or "uploaded_data"
            if table[0].isdigit():
                table = "t_" + table
            base, n = table, 2
            while table in used:
                table, n = f"{base}_{n}", n + 1
            used.add(table)
            clean = df.copy()
            clean.columns = [str(c).strip() for c in clean.columns]
            conn.register("_upload_df", clean)
            conn.execute(f'CREATE TABLE "{table}" AS SELECT * FROM _upload_df')
            conn.unregister("_upload_df")
        conn.execute("SET enable_external_access=false")
        cid = str(uuid4())
        self._connections[cid] = {"name": name, "engine": conn, "kind": "duckdb"}
        return self.describe(cid)

    def get(self, cid):
        if cid not in self._connections:
            raise KeyError("Connection not found. Reconnect your data source.")
        return self._connections[cid]

    def describe(self, cid):
        item = self.get(cid)
        if item["kind"] == "duckdb":
            rows = item["engine"].execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema='main'"
            ).fetchall()
            tables, dialect = sorted({r[0] for r in rows}), "duckdb"
        else:
            tables = inspect(item["engine"]).get_table_names()
            dialect = item["engine"].dialect.name
        return {"connection_id": cid, "name": item["name"], "dialect": dialect, "tables": tables}

    def foreign_keys(self, cid):
        item = self.get(cid)
        if item["kind"] == "duckdb":
            return []
        inspector = inspect(item["engine"])
        return [(t, fk["referred_table"]) for t in inspector.get_table_names()
                for fk in inspector.get_foreign_keys(t)]

    def schema(self, cid):
        item = self.get(cid)
        result = []
        if item["kind"] == "duckdb":
            rows = item["engine"].execute(
                "SELECT table_name, column_name, data_type FROM information_schema.columns "
                "WHERE table_schema='main' ORDER BY table_name, ordinal_position"
            ).fetchall()
            for table, col, dtype in rows:
                result.append({"table": table, "column": col, "type": str(dtype)})
        else:
            inspector = inspect(item["engine"])
            for table in inspector.get_table_names():
                for col in inspector.get_columns(table):
                    result.append({"table": table, "column": col["name"], "type": str(col["type"])})
        return result

    def schema_text(self, cid):
        grouped = {}
        for col in self.schema(cid):
            grouped.setdefault(col["table"], []).append(f'{col["column"]} ({col["type"]})')
        return "\n".join(f"TABLE {t}: " + ", ".join(cols) for t, cols in grouped.items())

    def value_hints(self, cid):
        """Real values of low-cardinality text columns, so the model cannot guess filters."""
        item, out = self.get(cid), []
        if item["kind"] != "duckdb":
            return ""
        for c in self.schema(cid):
            t, col = c["table"], c["column"]
            if c["type"] != "VARCHAR" or re.search("name|email|phone|address", col, re.I):
                continue
            a, b = col.replace('"', '""'), t.replace('"', '""')
            vals = item["engine"].cursor().execute(f'SELECT DISTINCT "{a}" FROM "{b}" LIMIT 26').fetchall()
            if len(vals) <= 25:
                out.append(f"{t}.{col}: " + ", ".join(repr(v[0]) for v in vals if v[0] is not None))
        return "\n".join(out)

    def execute(self, cid, sql):
        item = self.get(cid)
        if item["kind"] == "duckdb":
            return item["engine"].execute(sql).df()
        with item["engine"].connect() as conn:
            return pd.read_sql_query(text(sql), conn)

    def close(self, cid):
        item = self._connections.pop(cid, None)
        if item:
            try:
                item["engine"].close() if item["kind"] == "duckdb" else item["engine"].dispose()
            except Exception:
                pass

registry = DatabaseRegistry()

def read_upload(filename, raw):
    suffix = Path(filename).suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(io.BytesIO(raw))
    if suffix in (".xlsx", ".xls"):
        return pd.read_excel(io.BytesIO(raw))
    if suffix == ".json":
        return pd.read_json(io.BytesIO(raw))
    if suffix == ".parquet":
        return pd.read_parquet(io.BytesIO(raw))
    raise ValueError(f"Unsupported file type: {suffix}")
