"""The agent's notebook. It is kept between studies in one SQLite file.

Every idea, result, tool and verdict is written down as it happens. The AI never gets
the whole notebook, only the few notes that share the most unusual words with what it is doing.
"""
import json
import math
import re
import sqlite3
from collections import Counter
from datetime import datetime, timezone

TABLES = """
CREATE TABLE IF NOT EXISTS studies (id INTEGER PRIMARY KEY, started TEXT, goal TEXT, config TEXT, spent TEXT, stopped TEXT);
CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, study INTEGER, at TEXT, kind TEXT, title TEXT, text TEXT, record TEXT);
"""
COMMON = set("a an the of and or in on to is are be was were it its this that for with by as at from than more not no "
             "day days price prices market data test".split())


def words(text):
    return set(re.findall(r"[a-z0-9]{2,}", text.lower())) - COMMON


class Memory:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(TABLES)

    def _write(self, sql, *values):
        with self.db:   # saved at once, so a crash loses nothing that was finished
            return self.db.execute(sql, values).lastrowid

    def start_study(self, goal, config):
        return self._write("INSERT INTO studies (started, goal, config) VALUES (?, ?, ?)", _now(), goal, json.dumps(config))

    def end_study(self, study, spent, stopped):
        self._write("UPDATE studies SET spent = ?, stopped = ? WHERE id = ?", json.dumps(spent), stopped, study)

    def note(self, study, kind, title, text, record=None):
        """kind: data, idea, result, verdict, tool or problem. text is for reading; record holds the exact numbers."""
        return self._write("INSERT INTO notes (study, at, kind, title, text, record) VALUES (?, ?, ?, ?, ?, ?)",
                           study, _now(), kind, title, text, json.dumps(record))

    def notes(self, study=None, kind=None):
        rows = self.db.execute("SELECT * FROM notes WHERE (? IS NULL OR study = ?) AND (? IS NULL OR kind = ?) ORDER BY id",
                               (study, study, kind, kind))
        return [dict(row) | {"record": json.loads(row["record"])} for row in rows]

    def recall(self, about, limit=5, kinds=("verdict", "tool", "problem", "understanding"), before_study=None):
        """The notes that fit best. A shared word counts more when few notes contain it."""
        notes = [n for n in self.notes() if n["kind"] in kinds and (before_study is None or n["study"] < before_study)]
        found = [words(f"{n['title']} {n['text']}") for n in notes]
        how_common = Counter(word for these in found for word in these)
        wanted = words(about)

        def score(these):
            return sum(math.log(1 + len(notes) / how_common[word]) for word in wanted & these)
        ranked = sorted(zip(map(score, found), range(len(notes))), reverse=True)   # newest first when equal
        return [notes[i] for value, i in ranked[:limit] if value > 0]


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
