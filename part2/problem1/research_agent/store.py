"""Permanent memory in a SQLite file. Every step is saved as it happens,
so a crash loses at most the step in progress."""
import json
import sqlite3
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY, started TEXT, status TEXT, data_sha TEXT, config TEXT,
    llm_calls INTEGER DEFAULT 0, tokens INTEGER DEFAULT 0, seconds REAL DEFAULT 0);
CREATE TABLE IF NOT EXISTS experiments (
    id INTEGER PRIMARY KEY, run_id INTEGER, created TEXT, data_sha TEXT,
    title TEXT, reasoning TEXT, reject_if TEXT, code TEXT, code_hash TEXT, signal_hash TEXT,
    status TEXT, verdict TEXT, reasons TEXT, metrics TEXT);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY, run_id INTEGER, at TEXT, kind TEXT, detail TEXT);
"""


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def close(self):
        self.db.close()

    def _write(self, sql, values):
        with self.db:   # all or nothing
            return self.db.execute(sql, values).lastrowid

    # Runs
    def open_run(self, data_sha, config):
        """Continue an interrupted run on the same data and rules, or start a new one."""
        old = self.db.execute(
            "SELECT * FROM runs WHERE status='running' AND data_sha=? AND config=? ORDER BY id DESC",
            (data_sha, config)).fetchone()
        if old:
            return dict(old), True
        run_id = self._write("INSERT INTO runs (started, status, data_sha, config) VALUES (?, 'running', ?, ?)",
                             (_now(), data_sha, config))
        return dict(self.db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()), False

    def save_spending(self, run_id, llm_calls, tokens, seconds):
        self._write("UPDATE runs SET llm_calls=?, tokens=?, seconds=? WHERE id=?",
                    (llm_calls, tokens, seconds, run_id))

    def finish_run(self, run_id, reason):
        self._write("UPDATE runs SET status=? WHERE id=?", (f"finished: {reason}", run_id))

    # Experiments
    def start_experiment(self, run_id, data_sha, idea, code_hash):
        return self._write(
            "INSERT INTO experiments (run_id, created, data_sha, title, reasoning, reject_if, code, code_hash, status)"
            " VALUES (?,?,?,?,?,?,?,?,'running')",
            (run_id, _now(), data_sha, idea["title"], idea["reasoning"], idea["reject_if"], idea["code"], code_hash))

    def finish_experiment(self, experiment_id, status, verdict, reasons, metrics, signal_hash=None):
        self._write(
            "UPDATE experiments SET status=?, verdict=?, reasons=?, metrics=?, signal_hash=? WHERE id=?",
            (status, verdict, json.dumps(reasons), json.dumps(metrics), signal_hash, experiment_id))

    def experiments(self, data_sha):
        rows = self.db.execute("SELECT * FROM experiments WHERE data_sha=? ORDER BY id", (data_sha,))
        found = [dict(row) for row in rows]
        for row in found:
            row["reasons"] = json.loads(row["reasons"] or "[]")
            row["metrics"] = json.loads(row["metrics"] or "{}")
        return found

    # Diary of everything that happened
    def log(self, run_id, kind, detail):
        self._write("INSERT INTO events (run_id, at, kind, detail) VALUES (?,?,?,?)", (run_id, _now(), kind, detail))

    def events(self, run_id):
        return [dict(r) for r in self.db.execute("SELECT * FROM events WHERE run_id=? ORDER BY id", (run_id,))]
