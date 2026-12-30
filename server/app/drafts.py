"""Private operation batches scoped to one MCP server instance."""

from copy import deepcopy
from dataclasses import dataclass, replace
from threading import Lock
from typing import Any
from uuid import uuid4

from app import model
from app.store import Refused, Store


@dataclass(frozen=True)
class _Draft:
    project_id: str
    base: int
    doc: dict[str, Any]
    operations: tuple[dict[str, Any], ...] = ()

    def preview(self, draft_id: str) -> dict[str, Any]:
        return {
            "draft_id": draft_id,
            "base": self.base,
            "elements": deepcopy(self.doc["elements"]),
        }


class Drafts:
    def __init__(self, store: Store, run_id: str | None) -> None:
        self._store = store
        self._run_id = run_id
        # shortcut: drafts expire with the process; persist only if runs must survive restarts
        self._open: dict[str, _Draft] = {}
        self._submitted: dict[str, str] = {}
        self._lock = Lock()

    def start(self, project_id: str, base: int) -> dict[str, Any]:
        draft = _Draft(project_id, base, self._store.draft_base(project_id, base))
        draft_id = uuid4().hex
        with self._lock:
            self._open[draft_id] = draft
        return draft.preview(draft_id)

    def stage(self, draft_id: str, operations: list[dict[str, Any]]) -> dict[str, Any]:
        with self._lock:
            draft = self._find_open(draft_id)
            if len(draft.operations) + len(operations) > model.MAX_OPERATIONS:
                raise Refused(
                    f"a draft allows at most {model.MAX_OPERATIONS} operations"
                )
            batch = deepcopy(operations)
            doc = model.apply(draft.doc, batch)
            updated = replace(draft, doc=doc, operations=(*draft.operations, *batch))
            self._open[draft_id] = updated
            return updated.preview(draft_id)

    def submit(self, draft_id: str, note: str) -> dict[str, Any]:
        with self._lock:
            if proposal_id := self._submitted.get(draft_id):
                return self._store.proposal(proposal_id)
            draft = self._find_open(draft_id)
            if not draft.operations:
                raise Refused("draft has no staged operations")
            proposal = self._store.propose(
                draft.project_id,
                draft.base,
                list(draft.operations),
                "agent",
                note,
                self._run_id,
            )
            self._submitted[draft_id] = proposal["id"]
            del self._open[draft_id]
            return proposal

    def _find_open(self, draft_id: str) -> _Draft:
        if draft_id in self._submitted:
            raise Refused("draft was already submitted")
        if draft_id not in self._open:
            raise Refused("no such draft")
        return self._open[draft_id]
