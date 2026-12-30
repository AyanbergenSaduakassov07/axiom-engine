"""Projects, revisions and proposals in SQLite. Only approve() and undo() create a revision."""

import hashlib
import json
import sqlite3
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app import model
from app.ifc import schema_errors, to_ifc

SCHEMA = """
CREATE TABLE IF NOT EXISTS project(id TEXT PRIMARY KEY, name TEXT NOT NULL, head INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS revision(project TEXT NOT NULL, number INTEGER NOT NULL, doc TEXT NOT NULL,
  note TEXT NOT NULL, created TEXT NOT NULL, PRIMARY KEY(project, number));
CREATE TABLE IF NOT EXISTS restore(project TEXT NOT NULL, number INTEGER NOT NULL,
  same_as INTEGER NOT NULL, PRIMARY KEY(project, number));
CREATE TABLE IF NOT EXISTS restore(project TEXT NOT NULL, number INTEGER NOT NULL,
  same_as INTEGER NOT NULL, PRIMARY KEY(project, number));
CREATE TABLE IF NOT EXISTS undone(project TEXT NOT NULL, target INTEGER NOT NULL,
  source INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS proposal(id TEXT PRIMARY KEY, project TEXT NOT NULL, base INTEGER NOT NULL,
  operations TEXT NOT NULL, result TEXT NOT NULL, diff TEXT NOT NULL, digest TEXT NOT NULL,
  state TEXT NOT NULL, author TEXT NOT NULL, run_id TEXT, note TEXT NOT NULL, read_set TEXT NOT NULL,
  created TEXT NOT NULL, applied INTEGER);
CREATE TABLE IF NOT EXISTS event(seq INTEGER PRIMARY KEY, project TEXT NOT NULL, actor TEXT NOT NULL,
  kind TEXT NOT NULL, data TEXT NOT NULL, prev TEXT NOT NULL, hash TEXT NOT NULL);
"""


class Refused(ValueError):
    """A request that must not happen; the message is safe to show."""


def _dump(value: Any) -> str:
    return json.dumps(value, separators=(",", ":"))  # order matters: levels stack in it


def _sha(*parts: str) -> str:
    return hashlib.sha256("\x1f".join(parts).encode()).hexdigest()


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class Store:
    def __init__(self, directory: Path) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        self.path = directory / "axiom.sqlite"
        with self._tx() as db:
            for statement in SCHEMA.split(";"):
                db.execute(statement)
            # rows written before events had a time keep NULL and their old hash
            columns = [r["name"] for r in db.execute("PRAGMA table_info(event)")]
            if "at" not in columns:
                db.execute("ALTER TABLE event ADD COLUMN at TEXT")
            columns = [r["name"] for r in db.execute("PRAGMA table_info(proposal)")]
            if "checks" not in columns:
                db.execute("ALTER TABLE proposal ADD COLUMN checks TEXT")

    @contextmanager
    def _tx(self) -> Iterator[sqlite3.Connection]:
        """One write transaction; the web server and the MCP process share the file."""
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.execute("COMMIT")
        except BaseException:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    # ---- reads -----------------------------------------------------------------------------------

    def projects(self) -> list[dict[str, Any]]:
        with self._tx() as db:
            return [
                dict(r)
                for r in db.execute("SELECT id, name, head FROM project ORDER BY name")
            ]

    def project(self, project_id: str) -> dict[str, Any]:
        with self._tx() as db:
            head = self._project(db, project_id)
            revisions = db.execute(
                "SELECT number, note, created FROM revision WHERE project=? ORDER BY number DESC",
                (project_id,),
            ).fetchall()
            proposals = db.execute(
                "SELECT id FROM proposal WHERE project=? ORDER BY rowid DESC LIMIT 20",
                (project_id,),
            ).fetchall()
            return {
                **dict(head),
                "model": self._doc(db, project_id, head["head"]),
                "revisions": [dict(r) for r in revisions],
                "proposals": [self._proposal(db, r["id"]) for r in proposals],
            }

    def draft_base(self, project_id: str, base: int) -> dict[str, Any]:
        """Read a private copy of the requested revision if it is still current."""
        with self._tx() as db:
            self._require_head(db, project_id, base)
            return self._doc(db, project_id, base)

    def proposal(self, proposal_id: str) -> dict[str, Any]:
        with self._tx() as db:
            return self._proposal(db, proposal_id)

    def run_proposals(self, run_id: str) -> list[dict[str, Any]]:
        """What one agent run proposed (and rebases of it), oldest first."""
        with self._tx() as db:
            rows = db.execute(
                "SELECT id FROM proposal WHERE run_id=? ORDER BY rowid", (run_id,)
            ).fetchall()
            return [self._proposal(db, r["id"]) for r in rows]

    def events(self, project_id: str) -> list[dict[str, Any]]:
        with self._tx() as db:
            self._project(db, project_id)
            rows = db.execute(
                "SELECT * FROM event WHERE project=? ORDER BY seq", (project_id,)
            ).fetchall()
        return [{**dict(r), "data": json.loads(r["data"])} for r in rows]

    def verify_events(self) -> int | None:
        """`seq` of the first event that does not fit the chain, or None if all do."""
        # shortcut: rows cut off the end are not noticed; keep the head hash outside this file for that
        prev = ""
        with self._tx() as db:
            for r in db.execute("SELECT * FROM event ORDER BY seq"):
                parts = [prev, r["project"], r["actor"], r["kind"], r["data"]]
                if r["at"] is not None:
                    parts.append(r["at"])
                if r["prev"] != prev or r["hash"] != _sha(*parts):
                    return r["seq"]
                prev = r["hash"]
        return None

    def proposal_ifc(self, proposal_id: str) -> bytes:
        p = self.proposal(proposal_id)
        with self._tx() as db:
            name = self._project(db, p["project"])["name"]
        return to_ifc(p["project"], name, p["result"]).to_bytes()

    def export_ifc(self, project_id: str) -> bytes:
        with self._tx() as db:
            head = self._project(db, project_id)
            doc = self._doc(db, project_id, head["head"])
        return to_ifc(project_id, head["name"], doc).to_bytes()

    # ---- writes ----------------------------------------------------------------------------------

    def create_project(self, name: str) -> str:
        if not 1 <= len(name.strip()) <= 80:
            raise Refused("name must have 1 to 80 characters")
        project_id = uuid.uuid4().hex
        with self._tx() as db:
            db.execute("INSERT INTO project VALUES(?,?,0)", (project_id, name.strip()))
            self._revision(db, project_id, 0, model.empty(), "empty project")
        return project_id

    def propose(
        self,
        project_id: str,
        base: int,
        operations: list[dict[str, Any]],
        author: str,
        note: str = "",
        run_id: str | None = None,
    ) -> dict[str, Any]:
        with self._tx() as db:
            head = self._require_head(db, project_id, base)
            old = self._doc(db, project_id, base)
        new = model.apply(old, operations)
        changes = model.diff(old, new)
        if not any(changes.values()):
            raise Refused("these operations change nothing")
        if any(
            el["type"] == "level" for el in new["elements"].values()
        ):  # IFC needs a storey
            errors = schema_errors(to_ifc(project_id, head["name"], new))
            if errors:
                raise Refused(f"IFC schema check failed: {errors[0][:200]}")
        ids = {op.get(key) for op in operations for key in ("id", "wall", "level")}
        read_set = sorted(ids & old["elements"].keys())
        proposal_id = uuid.uuid4().hex
        digest = _sha(project_id, str(base), _dump(operations), _dump(new))
        with self._tx() as db:
            self._require_head(db, project_id, base)
            db.execute(
                "INSERT INTO proposal VALUES(?,?,?,?,?,?,?,'AWAITING_APPROVAL',?,?,?,?,?,NULL,NULL)",
                (proposal_id, project_id, base, _dump(operations), _dump(new), _dump(changes), digest,
                 author, run_id, note[:600], _dump(read_set), _now()),
            )  # fmt: skip
            self._event(
                db,
                project_id,
                author,
                "proposed",
                {"proposal": proposal_id, "digest": digest},
                run_id,
            )
            return self._proposal(db, proposal_id)

    def approve(self, proposal_id: str, digest: str, user: str) -> dict[str, Any]:
        """Apply exactly what was reviewed. Repeating an applied approval returns the same receipt."""
        with self._tx() as db:
            p = self._proposal(db, proposal_id)
            if p["digest"] != digest:
                raise Refused("digest does not match the reviewed proposal")
            if p["state"] == "APPLIED":
                return p
            if p["state"] != "AWAITING_APPROVAL":
                raise Refused(f"proposal is {p['state']}")
            self._unaltered(p, digest)
            head = self._project(db, p["project"])["head"]
            stale = p["base"] != head
            if stale:
                self._stale(db, p["project"], p)
            else:
                # applied first, so that _advance does not mark it stale
                db.execute(
                    "UPDATE proposal SET state='APPLIED', applied=? WHERE id=?",
                    (head + 1, proposal_id),
                )
                self._advance(
                    db, p["project"], head, p["result"], p["note"] or "change"
                )
                self._event(
                    db,
                    p["project"],
                    user,
                    "applied",
                    {"proposal": proposal_id, "digest": digest},
                    p["run_id"],
                )
        if stale:
            raise Refused("STALE: the model changed after this was proposed")
        return self.proposal(proposal_id)

    def reject(self, proposal_id: str, user: str) -> dict[str, Any]:
        with self._tx() as db:
            p = self._proposal(db, proposal_id)
            if p["state"] not in ("AWAITING_APPROVAL", "STALE"):
                raise Refused(f"proposal is {p['state']}")
            db.execute(
                "UPDATE proposal SET state='REJECTED' WHERE id=?", (proposal_id,)
            )
            data = {"proposal": proposal_id}
            self._event(db, p["project"], user, "rejected", data, p["run_id"])
            return self._proposal(db, proposal_id)

    def set_checks(self, proposal_id: str, checks: dict[str, Any]) -> None:
        """Keep what the norm check said with the proposal. It never changes its state."""
        with self._tx() as db:
            p = self._proposal(db, proposal_id)
            db.execute(
                "UPDATE proposal SET checks=? WHERE id=?",
                (_dump(checks), proposal_id),
            )
            data = {
                "proposal": proposal_id,
                "status": checks["status"],
                "new": len(checks.get("new", [])),
            }
            self._event(db, p["project"], "check", "checked", data, p["run_id"])

    def record(
        self,
        project_id: str,
        actor: str,
        kind: str,
        data: dict[str, Any],
        run_id: str,
    ) -> None:
        """An audit event that changes no model, such as the start or end of a run."""
        with self._tx() as db:
            self._event(db, project_id, actor, kind, data, run_id)

    def rebase(self, proposal_id: str, user: str) -> dict[str, Any]:
        """A NEW proposal from a stale one, only if it does exactly what was proposed before.

        Nothing is applied: the new digest needs its own approval. Geometric clashes between
        elements the model rules do not relate are not detected.
        """
        with self._tx() as db:
            p = self._proposal(db, proposal_id)
            if p["state"] != "STALE":
                raise Refused("only a stale proposal can be rebased")
            self._unaltered(p, p["digest"])
            head = self._project(db, p["project"])["head"]
            base_doc = self._doc(db, p["project"], p["base"])
            head_doc = self._doc(db, p["project"], head)
        before, after = base_doc["elements"], head_doc["elements"]
        result, changes = p["result"]["elements"], p["diff"]
        written = changes["added"] + changes["changed"]
        touched = {*p["read_set"], *written, *changes["removed"]}
        # the level and host wall of everything written must be as reviewed too
        touched |= {
            result[k][ref]
            for k in written
            for ref in ("level", "wall")
            if ref in result[k]
        }
        moved = sorted(k for k in touched if before.get(k) != after.get(k))
        if moved:
            raise Refused(f"STALE: changed since it was proposed: {', '.join(moved)}")
        # levels set elevations by their order, which no per-element comparison shows
        stacks = [
            [(k, v) for k, v in els.items() if v["type"] == "level"]
            for els in (before, after)
        ]
        if stacks[0] != stacks[1]:
            raise Refused("STALE: the levels changed since it was proposed")
        try:
            new = model.apply(head_doc, p["operations"])
        except model.OperationError as exc:
            raise Refused(f"STALE: no longer applies: {exc}") from exc
        if model.diff(head_doc, new) != changes or any(
            new["elements"][k] != result[k] for k in written
        ):
            raise Refused("STALE: it would now change something else; propose again")
        out = self.propose(
            p["project"], head, p["operations"], p["author"], p["note"], p["run_id"]
        )
        with self._tx() as db:
            data = {"from": proposal_id, "proposal": out["id"], "digest": out["digest"]}
            self._event(db, p["project"], user, "rebased", data, p["run_id"])
        return out

    def undo(self, project_id: str, expected_head: int, user: str) -> int:
        """A new revision equal to the one before `expected_head`; history is never removed."""
        with self._tx() as db:
            head = self._project(db, project_id)["head"]
            if head != expected_head or head == 0:
                raise Refused("nothing to undo, or the model changed; reload")
            # an undo records which revision it restored, so the next one steps back from there;
            # notes are agent-written text and are never read for this
            current = self._original(db, project_id, head)
            if current == 0:
                raise Refused("nothing to undo")
            target = self._original(db, project_id, current - 1)
            previous = self._doc(db, project_id, target)
            self._advance(db, project_id, head, previous, f"undo to revision {target}")
            db.execute(
                "INSERT INTO restore VALUES(?,?,?)", (project_id, head + 1, target)
            )
            db.execute(
                "INSERT INTO undone VALUES(?,?,?)", (project_id, target, current)
            )
            self._event(db, project_id, user, "undone", {"revision": head})
            return head + 1

    def redo(self, project_id: str, expected_head: int, user: str) -> int:
        """Bring back what the last undo removed; nothing to redo after a new change."""
        with self._tx() as db:
            head = self._project(db, project_id)["head"]
            if head != expected_head:
                raise Refused("the model changed; reload")
            row = db.execute(
                "SELECT source FROM undone WHERE project=? AND target=? ORDER BY rowid DESC",
                (project_id, self._original(db, project_id, head)),
            ).fetchone()
            if row is None:
                raise Refused("nothing to redo")
            doc = self._doc(db, project_id, row[0])
            self._advance(db, project_id, head, doc, f"redo of revision {row[0]}")
            db.execute(
                "INSERT INTO restore VALUES(?,?,?)", (project_id, head + 1, row[0])
            )
            self._event(db, project_id, user, "redone", {"revision": head})
            return head + 1

    # ---- internals -------------------------------------------------------------------------------

    def _project(self, db: sqlite3.Connection, project_id: str) -> sqlite3.Row:
        row = db.execute(
            "SELECT id, name, head FROM project WHERE id=?", (project_id,)
        ).fetchone()
        if row is None:
            raise Refused("no such project")
        return row

    def _require_head(
        self, db: sqlite3.Connection, project_id: str, base: int
    ) -> sqlite3.Row:
        project = self._project(db, project_id)
        if base != project["head"]:
            raise Refused(
                f"STALE: base revision {base}, current is {project['head']}; query again"
            )
        return project

    def _doc(
        self, db: sqlite3.Connection, project_id: str, number: int
    ) -> dict[str, Any]:
        row = db.execute(
            "SELECT doc FROM revision WHERE project=? AND number=?",
            (project_id, number),
        ).fetchone()
        return json.loads(row["doc"])

    def _proposal(self, db: sqlite3.Connection, proposal_id: str) -> dict[str, Any]:
        row = db.execute("SELECT * FROM proposal WHERE id=?", (proposal_id,)).fetchone()
        if row is None:
            raise Refused("no such proposal")
        out = dict(row)
        for key in ("operations", "diff", "read_set"):
            out[key] = json.loads(out[key])
        out["result"] = json.loads(out["result"])
        out["checks"] = json.loads(out["checks"]) if out["checks"] else None
        return out

    def _unaltered(self, p: dict[str, Any], digest: str) -> None:
        actual = _sha(
            p["project"], str(p["base"]), _dump(p["operations"]), _dump(p["result"])
        )
        if actual != digest:
            raise Refused("the stored proposal was altered after it was made")

    def _stale(
        self, db: sqlite3.Connection, project_id: str, p: dict[str, Any]
    ) -> None:
        db.execute("UPDATE proposal SET state='STALE' WHERE id=?", (p["id"],))
        data = {"proposal": p["id"]}
        self._event(db, project_id, "server", "stale", data, p["run_id"])

    def _original(self, db: sqlite3.Connection, project_id: str, number: int) -> int:
        """The revision whose content `number` has."""
        row = db.execute(
            "SELECT same_as FROM restore WHERE project=? AND number=?",
            (project_id, number),
        ).fetchone()
        return row[0] if row else number

    def _revision(
        self,
        db: sqlite3.Connection,
        project_id: str,
        number: int,
        doc: dict[str, Any],
        note: str,
    ) -> None:
        db.execute(
            "INSERT INTO revision VALUES(?,?,?,?,?)",
            (project_id, number, _dump(doc), note, _now()),
        )

    def _advance(
        self,
        db: sqlite3.Connection,
        project_id: str,
        head: int,
        doc: dict[str, Any],
        note: str,
    ) -> None:
        self._revision(db, project_id, head + 1, doc, note)
        # proposals made against an older model can no longer be applied
        for row in db.execute(
            "SELECT id, run_id FROM proposal WHERE project=? AND state='AWAITING_APPROVAL'",
            (project_id,),
        ).fetchall():
            self._stale(db, project_id, dict(row))
        db.execute("UPDATE project SET head=? WHERE id=?", (head + 1, project_id))

    def _event(
        self,
        db: sqlite3.Connection,
        project_id: str,
        actor: str,
        kind: str,
        data: dict[str, Any],
        run_id: str | None = None,
    ) -> None:
        last = db.execute("SELECT hash FROM event ORDER BY seq DESC LIMIT 1").fetchone()
        prev = last["hash"] if last else ""
        body = _dump({**data, "run_id": run_id} if run_id else data)
        at = _now()
        digest = _sha(prev, project_id, actor, kind, body, at)
        db.execute(
            "INSERT INTO event(project, actor, kind, data, prev, hash, at) VALUES(?,?,?,?,?,?,?)",
            (project_id, actor, kind, body, prev, digest, at),
        )
