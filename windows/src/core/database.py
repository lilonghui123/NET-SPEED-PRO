"""NET SPEED PRO - SQLite 历史记录与测速服务器管理"""
from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from .config import app_data_dir

DB_PATH = app_data_dir() / "netspeedpro.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts INTEGER NOT NULL,
    test_time TEXT NOT NULL,
    server TEXT,
    final_url TEXT,
    ping REAL, jitter REAL, loss REAL,
    dl_avg REAL, dl_max REAL,
    ul_avg REAL, ul_max REAL,
    threads INTEGER,
    bytes_dl INTEGER, bytes_ul INTEGER,
    duration REAL,
    kind TEXT,
    notes TEXT,
    raw TEXT
);
CREATE INDEX IF NOT EXISTS idx_results_ts ON results(ts DESC);

CREATE TABLE IF NOT EXISTS servers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    download TEXT NOT NULL,
    upload TEXT,
    note TEXT,
    last_ping REAL,
    last_dl REAL,
    last_check REAL
);
"""


class Database:
    def __init__(self, path: Optional[Path] = None):
        self.path = Path(path) if path else DB_PATH
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        return conn

    def _init(self):
        with self._conn() as c:
            c.executescript(SCHEMA)

    # ---------------- 结果 ----------------
    def add_result(self, r: Dict[str, Any]) -> int:
        sql = ("INSERT INTO results (ts,test_time,server,final_url,ping,jitter,loss,dl_avg,dl_max,"
               "ul_avg,ul_max,threads,bytes_dl,bytes_ul,duration,kind,notes,raw) "
               "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)")
        notes = r.get("notes") or []
        with self._conn() as c:
            cur = c.execute(sql, (
                int(r.get("ts") or time.time()), r.get("test_time") or time.strftime("%Y-%m-%d %H:%M:%S"),
                r.get("server", ""), r.get("final_url", ""), r.get("ping", 0.0), r.get("jitter", 0.0),
                r.get("loss", 0.0), r.get("dl_avg", 0.0), r.get("dl_max", 0.0), r.get("ul_avg", 0.0),
                r.get("ul_max", 0.0), int(r.get("threads") or 0), int(r.get("bytes_dl") or 0),
                int(r.get("bytes_ul") or 0), float(r.get("duration") or 0.0), r.get("kind", "full"),
                json.dumps(notes, ensure_ascii=False), json.dumps(r, ensure_ascii=False, default=str)))
            return int(cur.lastrowid)

    def list_results(self, limit: int = 200, offset: int = 0, keyword: str = "") -> List[Dict[str, Any]]:
        sql = "SELECT * FROM results"
        args: List[Any] = []
        if keyword:
            sql += " WHERE server LIKE ? OR final_url LIKE ? OR test_time LIKE ?"
            k = f"%{keyword}%"
            args += [k, k, k]
        sql += " ORDER BY ts DESC LIMIT ? OFFSET ?"
        args += [limit, offset]
        with self._conn() as c:
            rows = c.execute(sql, args).fetchall()
        return [dict(r) for r in rows]

    def recent(self, n: int = 30) -> List[Dict[str, Any]]:
        rows = self.list_results(limit=n)
        return list(reversed(rows))

    def count(self) -> int:
        with self._conn() as c:
            return int(c.execute("SELECT COUNT(*) FROM results").fetchone()[0])

    def delete(self, rid: int):
        with self._conn() as c:
            c.execute("DELETE FROM results WHERE id=?", (rid,))

    def clear(self):
        with self._conn() as c:
            c.execute("DELETE FROM results")

    def aggregate(self) -> Dict[str, Any]:
        with self._conn() as c:
            row = c.execute(
                "SELECT COUNT(*) n, MAX(dl_max) dl_max, AVG(dl_avg) dl_avg, MAX(ul_max) ul_max, "
                "AVG(ul_avg) ul_avg, MIN(ping) ping_min, AVG(ping) ping_avg FROM results "
                "WHERE dl_avg > 0 OR ul_avg > 0").fetchone()
        return dict(row) if row else {}

    # ---------------- 服务器 ----------------
    def upsert_server(self, s: Dict[str, Any]):
        with self._conn() as c:
            c.execute(
                "INSERT INTO servers (name,download,upload,note) VALUES (?,?,?,?) "
                "ON CONFLICT(name) DO UPDATE SET download=excluded.download, "
                "upload=excluded.upload, note=excluded.note",
                (s.get("name"), s.get("download"), s.get("upload", ""), s.get("note", "")))

    def update_server_stat(self, name: str, ping: float, dl: float):
        with self._conn() as c:
            c.execute("UPDATE servers SET last_ping=?, last_dl=?, last_check=? WHERE name=?",
                      (ping, dl, time.time(), name))

    def list_servers(self) -> List[Dict[str, Any]]:
        with self._conn() as c:
            rows = c.execute("SELECT * FROM servers ORDER BY last_dl DESC, id ASC").fetchall()
        return [dict(r) for r in rows]

    def delete_server(self, sid: int):
        with self._conn() as c:
            c.execute("DELETE FROM servers WHERE id=?", (sid,))

    def seed_servers(self, servers: List[Dict[str, Any]]):
        if self.list_servers():
            return
        for s in servers:
            self.upsert_server(s)