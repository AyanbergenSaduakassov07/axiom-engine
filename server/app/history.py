"""The chat on screen, kept in its own SQLite file so it survives a restart. No keys or tokens."""

import logging
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

log = logging.getLogger(__name__)
SCHEMA = "CREATE TABLE IF NOT EXISTS line(seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, text TEXT NOT NULL)"


@contextmanager
def _tx(path: Path) -> Iterator[sqlite3.Connection]:
    db = sqlite3.connect(path, timeout=10)
    try:
        with db:
            db.execute(SCHEMA)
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
