"""The chat, swarm plan and totals, kept in their own SQLite file. No keys or tokens."""

import json
import logging
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)
SCHEMA = "CREATE TABLE IF NOT EXISTS line(seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, text TEXT NOT NULL)"
STATE = "CREATE TABLE IF NOT EXISTS state(id INTEGER PRIMARY KEY, value TEXT NOT NULL)"


@contextmanager
def _tx(path: Path) -> Iterator[sqlite3.Connection]:
    db = sqlite3.connect(path, timeout=10)
    try:
        with db:
            db.execute(SCHEMA)
            db.execute(STATE)
            yield db
    finally:
        db.close()


def load(path: Path) -> list[dict[str, str]]:
    try:
        with _tx(path) as db:
            rows = db.execute("SELECT kind, text FROM line ORDER BY seq").fetchall()
    except sqlite3.Error:
        log.exception("could not read the chat history")
        return []
    return [{"kind": kind, "text": text} for kind, text in rows]


def save(path: Path, lines: list[dict[str, str]]) -> None:
    """Replaces what is stored; a failure is logged, so it never stops a run."""
    try:
        with _tx(path) as db:
            db.execute("DELETE FROM line")
            db.executemany(
                "INSERT INTO line(kind, text) VALUES(?, ?)",
                [(line["kind"], line["text"]) for line in lines],
            )
    except sqlite3.Error:
        log.exception("could not save the chat history")


def load_state(path: Path) -> dict[str, Any]:
    try:
        with _tx(path) as db:
            row = db.execute("SELECT value FROM state WHERE id = 1").fetchone()
        return json.loads(row[0]) if row else {}
    except (sqlite3.Error, json.JSONDecodeError):
        log.exception("could not read the swarm plan and totals")
        return {}


def save_state(path: Path, state: dict[str, Any]) -> None:
    try:
        with _tx(path) as db:
            db.execute(
                "INSERT OR REPLACE INTO state(id, value) VALUES(1, ?)",
                (json.dumps(state),),
            )
    except sqlite3.Error:
        log.exception("could not save the swarm plan and totals")
