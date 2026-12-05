import json
import os
import sqlite3
from contextlib import contextmanager

import numpy as np

from .embeddings import backend, embed
from .schemas import Job, Profile

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, data TEXT, hash TEXT, vec BLOB,
                                source TEXT, active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, profile TEXT, prefs TEXT DEFAULT '{}');
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, user_id TEXT, kind TEXT, value TEXT,
                                  at TEXT DEFAULT CURRENT_TIMESTAMP);
"""


@contextmanager
def connect():
    con = sqlite3.connect(os.getenv("DB_PATH", "jobmatch.db"), timeout=10)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    try:
        with con:
            yield con
    finally:
        con.close()


def sync_jobs(jobs: list[Job], source: str) -> dict:
    """Add new, re-embed changed, expire missing. `jobs` is the full current list for a source."""
    stats = {"added": 0, "updated": 0, "unchanged": 0, "expired": 0}
    with connect() as con:
        old = {r["id"]: r for r in con.execute("SELECT id, hash, active FROM jobs WHERE source=?", (source,))}
        for job in jobs:
            data = job.model_dump_json()
            h = f"{backend()}:{data}"
            prev = old.get(job.id)
            if prev and prev["hash"] == h:
                stats["unchanged"] += 1
                con.execute("UPDATE jobs SET active=1 WHERE id=?", (job.id,))
                continue
            stats["updated" if prev else "added"] += 1
            vec = embed(f"{job.title}. {job.description} {' '.join(job.skills)}")
            con.execute("INSERT OR REPLACE INTO jobs VALUES(?,?,?,?,?,1)",
                        (job.id, data, h, vec.tobytes(), source))
        for gone in set(old) - {j.id for j in jobs}:
            if old[gone]["active"]:
                con.execute("UPDATE jobs SET active=0 WHERE id=?", (gone,))
                stats["expired"] += 1
    return stats


def active_jobs() -> list[tuple[Job, np.ndarray]]:
    with connect() as con:
        rows = con.execute("SELECT data, vec FROM jobs WHERE active=1").fetchall()
    return [(Job.model_validate_json(r["data"]), np.frombuffer(r["vec"], dtype=np.float32)) for r in rows]


def get_job(job_id: str) -> Job | None:
    with connect() as con:
        r = con.execute("SELECT data FROM jobs WHERE id=? AND active=1", (job_id,)).fetchone()
    return Job.model_validate_json(r["data"]) if r else None


def get_user(user_id: str) -> tuple[Profile, dict]:
    with connect() as con:
        r = con.execute("SELECT profile, prefs FROM users WHERE id=?", (user_id,)).fetchone()
    if not r:
        return Profile(), {}
    return Profile.model_validate_json(r["profile"] or "{}"), json.loads(r["prefs"])


def save_user(user_id: str, profile: Profile | None = None, prefs: dict | None = None):
    old_profile, old_prefs = get_user(user_id)
    with connect() as con:
        con.execute("INSERT OR REPLACE INTO users VALUES(?,?,?)",
                    (user_id, (profile or old_profile).model_dump_json(),
                     json.dumps(old_prefs if prefs is None else prefs)))


def log_event(user_id: str, kind: str, value: str):
    with connect() as con:
        con.execute("INSERT INTO events(user_id, kind, value) VALUES(?,?,?)", (user_id, kind, value))


def history(user_id: str, kind: str, limit: int = 10) -> list[str]:
    with connect() as con:
        rows = con.execute("SELECT value FROM events WHERE user_id=? AND kind=? ORDER BY id DESC LIMIT ?",
                           (user_id, kind, limit)).fetchall()
    return [r["value"] for r in rows][::-1]


def delete_user(user_id: str):
    with connect() as con:
        con.execute("DELETE FROM users WHERE id=?", (user_id,))
        con.execute("DELETE FROM events WHERE user_id=?", (user_id,))
