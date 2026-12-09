"""Historique consultable de toutes les actions (SQLite local)."""
import sqlite3
import threading
import time

from .paths import data_dir


class History:
    def __init__(self, db_path=None):
        self._path = str(db_path or (data_dir() / "history.db"))
        self._lock = threading.Lock()
        with self._conn() as c:
            c.execute(
                """CREATE TABLE IF NOT EXISTS actions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts REAL NOT NULL,
                    action TEXT NOT NULL,
                    level TEXT NOT NULL,
                    details TEXT,
                    outcome TEXT NOT NULL
                )"""
            )

    def _conn(self):
        return sqlite3.connect(self._path)

    def add(self, action: str, level: str, details: str, outcome: str) -> None:
        with self._lock, self._conn() as c:
            c.execute(
                "INSERT INTO actions (ts, action, level, details, outcome) VALUES (?,?,?,?,?)",
                (time.time(), action, level, details[:500], outcome),
            )

    def recent(self, limit: int = 100) -> list:
        with self._lock, self._conn() as c:
            rows = c.execute(
                "SELECT id, ts, action, level, details, outcome FROM actions "
                "ORDER BY id DESC LIMIT ?",
                (int(limit),),
            ).fetchall()
        keys = ("id", "ts", "action", "level", "details", "outcome")
        return [dict(zip(keys, r)) for r in rows]

    def purge_older_than(self, days: int) -> int:
        cutoff = time.time() - days * 86400
        with self._lock, self._conn() as c:
            return c.execute("DELETE FROM actions WHERE ts < ?", (cutoff,)).rowcount
