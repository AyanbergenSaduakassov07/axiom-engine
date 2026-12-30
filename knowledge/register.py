"""Load JSON-compatible YAML registers. See register.yaml for the schema."""

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

logger = logging.getLogger(__name__)

_PLACEHOLDERS = {"tbd", "unknown", "none", "n/a", "?", "-"}


@dataclass(frozen=True)
class NormEntry:
    designation: str
    edition: str | None
    amendments: tuple[str, ...] | None
    jurisdiction: str
    status: Literal["unverified", "verified"]
    verifier: str | None


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate object key")
    return result


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _parse_entry(entry: object) -> NormEntry:
    fields = {
        "designation",
        "edition",
        "amendments",
        "jurisdiction",
        "status",
        "verifier",
    }
    if not isinstance(entry, dict) or entry.keys() != fields:
        raise ValueError("invalid entry fields")
    designation, jurisdiction = entry["designation"], entry["jurisdiction"]
    if not (_text(designation) and _text(jurisdiction)):
        raise ValueError("invalid designation or jurisdiction")
    status = entry["status"]
    if status not in ("unverified", "verified"):
        raise ValueError("invalid verification status")
    edition, amendments, verifier = (
        entry["edition"],
        entry["amendments"],
        entry["verifier"],
    )
    for value in (edition, verifier):
        if not _text(value) and (value is not None or status == "verified"):
            raise ValueError("invalid edition or verifier")
        if status == "verified" and value.strip().casefold() in _PLACEHOLDERS:
            raise ValueError("placeholder edition or verifier")
    if amendments is None:
        if status == "verified":
            raise ValueError("missing amendments")
    elif not isinstance(amendments, list) or not all(map(_text, amendments)):
        raise ValueError("invalid amendments")

    return NormEntry(
        designation,
        edition,
        None if amendments is None else tuple(amendments),
        jurisdiction,
        status,
        verifier,
    )


def load_register(path: Path) -> dict[tuple[str, str], NormEntry]:
    """Index entries by (jurisdiction, designation). Reject an invalid file as a whole."""
    try:
        data = json.loads(
            path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object
        )
        if not isinstance(data, dict) or data.keys() != {"entries"}:
            raise ValueError("expected a register with entries")
        if not isinstance(data["entries"], list):
            raise TypeError("expected a list of entries")
        register = {}
        for entry in map(_parse_entry, data["entries"]):
            key = (entry.jurisdiction, entry.designation)
            if key in register:
                raise ValueError("duplicate jurisdiction and designation")
            register[key] = entry
        return register
    except (OSError, TypeError, ValueError, RecursionError) as exc:
        logger.warning("Norm register unavailable: %s", exc)
        return {}


def verification_status(
    register: dict[tuple[str, str], NormEntry], jurisdiction: str, designation: str
) -> Literal["VERIFIED", "UNKNOWN"]:
    """Return the register's verification status for a document."""
    entry = register.get((jurisdiction, designation))
    return "VERIFIED" if entry is not None and entry.status == "verified" else "UNKNOWN"
