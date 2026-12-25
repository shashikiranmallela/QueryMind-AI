import sqlite3, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "evals")]
from app.memory import Memory
from app.retrieval import rank_tables
import benchmark

class CoreTests(unittest.TestCase):
    def test_memory_persists_and_is_isolated(self):
        p = str(Path(tempfile.mkdtemp()) / "m.db")
        Memory(p).add("a", "q1", "SELECT 1", "one")
        self.assertIn("q1", Memory(p).history("a"))
        self.assertEqual(Memory(p).history("b"), "")

    def test_retrieval(self):
        s = [{"table": t, "column": c, "type": "TEXT"} for t, c in [("logs", "message"), ("customers", "name")]]
        self.assertTrue(rank_tables(s, "list each customer", 1).startswith("TABLE customers"))

    def test_benchmark_gold_queries_run(self):
        db = sqlite3.connect(":memory:"); db.executescript(benchmark.SETUP)
        for _, sql in benchmark.CASES:
            self.assertTrue(db.execute(sql).fetchall())

class SecurityTests(unittest.TestCase):
    def test_policy(self):
        try:
            from app.security import validate_sql
        except ImportError:
            self.skipTest("sqlglot not installed")
        for dialect in ("duckdb", "postgresql"):
            validate_sql("SELECT * FROM sales", dialect, tables=["sales"])
            for bad in ("SELECT * FROM '/etc/passwd'", "SELECT * FROM read_text('x')", "SELECT * FROM secrets", "DROP TABLE sales"):
                with self.assertRaises(ValueError):
                    validate_sql(bad, dialect, tables=["sales"])

if __name__ == "__main__":
    unittest.main()

class VectorTests(unittest.TestCase):
    schema = [{"table": t, "column": "id", "type": "INT"} for t in ("logs", "orders", "customers")]

    def test_vector_search_and_foreign_keys(self):
        from app.retrieval import retrieve
        fake = lambda text: (1.0, 0.0) if "order" in text else (0.0, 1.0)
        text, method = retrieve(self.schema, "orders", [("orders", "customers")], 1, fake)
        self.assertEqual(method, "vector search")
        self.assertIn("TABLE customers", text)
        self.assertNotIn("TABLE logs", text)

    def test_fallback(self):
        from app.retrieval import retrieve
        def broken(text): raise ImportError("no model")
        self.assertEqual(retrieve(self.schema, "logs", (), 1, broken)[1], "TF-IDF fallback")
