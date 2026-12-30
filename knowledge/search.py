"""Search the citation metadata in a loaded project norm register."""

from typing import Literal, TypedDict

from knowledge.register import NormEntry, verification_status


class NormCitation(TypedDict):
    designation: str
    edition: str | None
    amendments: tuple[str, ...] | None
    jurisdiction: str
    verifier: str | None
    verification_status: Literal["VERIFIED", "UNKNOWN"]


def _normalize(text: str) -> str:
    return " ".join(text.casefold().split())


def search(
    register: dict[tuple[str, str], NormEntry], query: str
) -> list[NormCitation] | Literal["UNKNOWN"]:
    """Match a phrase in designation, edition, amendments, or jurisdiction."""
    query = _normalize(query)
    if not query:
        return "UNKNOWN"

    matches: list[NormCitation] = []
    for entry in register.values():
        fields = (
            entry.designation,
            entry.edition or "",
            entry.jurisdiction,
            *(entry.amendments or ()),
        )
        if any(query in _normalize(field) for field in fields):
            matches.append(
                {
                    "designation": entry.designation,
                    "edition": entry.edition,
                    "amendments": entry.amendments,
                    "jurisdiction": entry.jurisdiction,
                    "verifier": entry.verifier,
                    "verification_status": verification_status(
                        register, entry.jurisdiction, entry.designation
                    ),
                }
            )
    return matches or "UNKNOWN"
