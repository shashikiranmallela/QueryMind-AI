"""Execution accuracy: run from the project root: python evals/benchmark.py"""
import sqlite3, sys, tempfile, time
from pathlib import Path

SETUP = """
CREATE TABLE customers(id INTEGER PRIMARY KEY, name TEXT, city TEXT);
CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INTEGER, amount REAL, status TEXT, order_date TEXT);
INSERT INTO customers VALUES(1,'Asha','Hyderabad'),(2,'Ravi','Pune'),(3,'Meera','Hyderabad'),(4,'John','Delhi');
INSERT INTO orders VALUES(1,1,500,'paid','2026-01-05'),(2,1,300,'paid','2026-02-10'),
(3,2,900,'paid','2026-02-11'),(4,3,200,'cancelled','2026-03-01'),(5,3,700,'paid','2026-03-15');
"""
CASES = [
 ("How many customers are there?", "SELECT COUNT(*) FROM customers"),
 ("Total amount of paid orders", "SELECT SUM(amount) FROM orders WHERE status='paid'"),
 ("Number of customers in each city", "SELECT city, COUNT(*) FROM customers GROUP BY city"),
 ("Name of the customer with the highest paid total", "SELECT c.name FROM customers c JOIN orders o ON o.customer_id=c.id WHERE o.status='paid' GROUP BY c.id ORDER BY SUM(o.amount) DESC LIMIT 1"),
 ("Names of customers who have no orders", "SELECT name FROM customers WHERE id NOT IN (SELECT customer_id FROM orders)"),
 ("Average order amount", "SELECT AVG(amount) FROM orders"),
 ("Paid revenue by month as YYYY-MM and total", "SELECT substr(order_date,1,7), SUM(amount) FROM orders WHERE status='paid' GROUP BY 1"),
 ("How many orders were cancelled?", "SELECT COUNT(*) FROM orders WHERE status='cancelled'"),
 ("Paid revenue per city: city and total", "SELECT c.city, SUM(o.amount) FROM customers c JOIN orders o ON o.customer_id=c.id WHERE o.status='paid' GROUP BY c.city"),
 ("Largest order amount", "SELECT MAX(amount) FROM orders"),
 ("What is our revenue?", "SELECT SUM(amount) FROM orders WHERE status='paid'"),
 ("List the names of our VIP customers", "SELECT c.name FROM customers c JOIN orders o ON o.customer_id=c.id WHERE o.status='paid' GROUP BY c.id HAVING SUM(o.amount)>750"),
 ("How many active customers do we have?", "SELECT COUNT(DISTINCT customer_id) FROM orders WHERE status='paid' AND order_date>='2026-02-01'"),
]
RULES = """- Revenue means the total amount of orders with status paid.
- A VIP customer has a paid order total above 750.
- An active customer has at least one paid order on or after 2026-02-01.
"""

def normalise(rows):
    return sorted(repr([round(float(v), 2) if isinstance(v, (int, float)) else v for v in r]) for r in rows)

def main():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
    import os
    rules = Path(tempfile.mkdtemp()) / "rules.md"
    rules.write_text("" if "--no-rules" in sys.argv else RULES, encoding="utf-8")
    os.environ["GLOSSARY_PATH"] = str(rules)
    from app.config import settings
    from app.database import registry
    from app.agents.graph import run_agent
    # settings reads .env from the current folder, so load the backend's file explicitly
    settings.__init__(_env_file=Path(__file__).resolve().parents[1] / "backend" / ".env")
    path = Path(tempfile.mkdtemp()) / "bench.db"
    db = sqlite3.connect(path); db.executescript(SETUP); db.commit()
    cid = registry.connect_url("bench", f"sqlite:///{path}")["connection_id"]
    passed, start = 0, time.time()
    for question, gold in CASES:
        try:
            got = run_agent(question, cid)["dataframe"].values.tolist()
            ok = normalise(got) == normalise(db.execute(gold).fetchall())
        except Exception as exc:
            ok = False; print(exc)
        passed += ok
        print("PASS" if ok else "FAIL", question)
    print(f"Execution accuracy: {passed}/{len(CASES)}; {(time.time()-start)/len(CASES):.1f}s per question")

if __name__ == "__main__":
    main()
