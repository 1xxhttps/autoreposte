from __future__ import annotations
import sqlite3
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

SCHEMA = """
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sources (
 username TEXT PRIMARY KEY, peer_id INTEGER, enabled INTEGER NOT NULL DEFAULT 1,
 added_at TEXT NOT NULL, last_error TEXT
);
CREATE TABLE IF NOT EXISTS processed (
 source TEXT NOT NULL, message_id INTEGER NOT NULL, group_key TEXT,
 status TEXT NOT NULL DEFAULT 'seen', destination_message_id INTEGER,
 created_at TEXT NOT NULL, error TEXT,
 PRIMARY KEY(source, message_id)
);
CREATE TABLE IF NOT EXISTS publications (
 id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT NOT NULL, source_message_id INTEGER NOT NULL,
 destination_message_id INTEGER, kind TEXT NOT NULL DEFAULT 'signal',
 result TEXT NOT NULL DEFAULT 'unknown', created_at TEXT NOT NULL,
 UNIQUE(source, source_message_id)
);
CREATE TABLE IF NOT EXISTS logs (
 id INTEGER PRIMARY KEY AUTOINCREMENT, level TEXT NOT NULL, message TEXT NOT NULL, created_at TEXT NOT NULL
);
"""
class Database:
    def __init__(self, path: Path, timezone: str = "UTC"):
        self.path, self.timezone = path, timezone
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.init()
    def connect(self):
        con = sqlite3.connect(self.path, timeout=30)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys=ON")
        return con
    def now(self):
        return datetime.now(ZoneInfo(self.timezone)).isoformat(timespec="seconds")
    def init(self):
        with self.connect() as c: c.executescript(SCHEMA)
        try: self.path.chmod(0o600)
        except OSError: pass
    def setting(self, key, default=""):
        with self.connect() as c:
            r = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
            return r["value"] if r else default
    def set_setting(self, key, value):
        with self.connect() as c:
            c.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))
    def add_source(self, username, peer_id=None):
        with self.connect() as c:
            c.execute("INSERT INTO sources(username,peer_id,enabled,added_at) VALUES(?,?,1,?) ON CONFLICT(username) DO UPDATE SET peer_id=excluded.peer_id,enabled=1", (username, peer_id, self.now()))
    def sources(self, enabled_only=False):
        with self.connect() as c:
            q = "SELECT * FROM sources" + (" WHERE enabled=1" if enabled_only else "") + " ORDER BY username"
            return c.execute(q).fetchall()
    def remove_source(self, username):
        with self.connect() as c: c.execute("DELETE FROM sources WHERE username=?", (username,))
    def toggle_source(self, username):
        with self.connect() as c:
            c.execute("UPDATE sources SET enabled=1-enabled WHERE username=?", (username,))
            r = c.execute("SELECT enabled FROM sources WHERE username=?", (username,)).fetchone()
            return None if r is None else bool(r["enabled"])
    def mark_processed(self, source, message_id, status="seen", group_key=None, destination_message_id=None, error=None):
        with self.connect() as c:
            cur = c.execute("INSERT OR IGNORE INTO processed(source,message_id,group_key,status,destination_message_id,created_at,error) VALUES(?,?,?,?,?,?,?)",
                (source, message_id, group_key, status, destination_message_id, self.now(), error))
            return cur.rowcount == 1
    def is_processed(self, source, message_id):
        with self.connect() as c:
            return c.execute("SELECT 1 FROM processed WHERE source=? AND message_id=?", (source, message_id)).fetchone() is not None
    def update_processed(self, source, message_id, status, destination_message_id=None, error=None):
        with self.connect() as c:
            c.execute("UPDATE processed SET status=?,destination_message_id=?,error=? WHERE source=? AND message_id=?",
                      (status, destination_message_id, error, source, message_id))
    def publication(self, source, message_id, dest_id, kind="signal", result="unknown"):
        with self.connect() as c:
            c.execute("INSERT OR IGNORE INTO publications(source,source_message_id,destination_message_id,kind,result,created_at) VALUES(?,?,?,?,?,?)",
                      (source, message_id, dest_id, kind, result, self.now()))
    def log(self, level, message):
        safe = str(message)[:1500]
        with self.connect() as c: c.execute("INSERT INTO logs(level,message,created_at) VALUES(?,?,?)", (level, safe, self.now()))
    def recent_logs(self, limit=12):
        with self.connect() as c: return c.execute("SELECT * FROM logs ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    def recent_publications(self, limit=10):
        with self.connect() as c: return c.execute("SELECT * FROM publications ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    def daily_stats(self):
        day = self.now()[:10]
        with self.connect() as c:
            rows = c.execute("SELECT result,COUNT(*) n FROM publications WHERE substr(created_at,1,10)=? GROUP BY result", (day,)).fetchall()
        counts = {r["result"]: r["n"] for r in rows}
        wins, losses = counts.get("win", 0), counts.get("loss", 0)
        settled = wins + losses
        return {"total": sum(counts.values()), "wins": wins, "losses": losses,
                "unknown": counts.get("unknown", 0), "win_rate": (wins / settled * 100 if settled else None)}
    def set_result(self, publication_id, result):
        if result not in {"win", "loss", "unknown"}: raise ValueError("نتیجه نامعتبر است")
        with self.connect() as c: return c.execute("UPDATE publications SET result=? WHERE id=?", (result, publication_id)).rowcount
