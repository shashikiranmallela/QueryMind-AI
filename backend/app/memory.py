"""Conversation memory that survives server restarts."""
import sqlite3
from contextlib import closing

class Memory:
    def __init__(self, path="memory.db"):
        self.path = path
        self._run("CREATE TABLE IF NOT EXISTS turns(id INTEGER PRIMARY KEY, conv TEXT, question TEXT, sql TEXT, answer TEXT)")

    def _run(self, query, args=()):
        with closing(sqlite3.connect(self.path)) as db, db:
            return db.execute(query, args).fetchall()

    def add(self, conv, question, sql, answer):
        self._run("INSERT INTO turns(conv,question,sql,answer) VALUES(?,?,?,?)", (conv, question, sql, answer))

    def history(self, conv, limit=4):
        rows = self._run("SELECT question,sql,answer FROM turns WHERE conv=? ORDER BY id DESC LIMIT ?", (conv, limit))
        return "\n".join(f"User: {q}\nSQL: {s}\nAnswer: {a[:500]}" for q, s, a in reversed(rows))
