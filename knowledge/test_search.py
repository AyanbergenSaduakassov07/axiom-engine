from pathlib import Path

import pytest

from knowledge.register import NormEntry, load_register
from knowledge.search import search

KZ_REGISTER = Path(__file__).parent / "kz" / "register.yaml"


def test_designation_returns_only_citation_and_verification() -> None:
    assert search(load_register(KZ_REGISTER), "  сп   рк 3.02-101-2012 ") == [
        {
            "designation": "СП РК 3.02-101-2012",
            "edition": None,
            "amendments": None,
            "jurisdiction": "KZ",
            "verifier": None,
            "verification_status": "UNKNOWN",
        }
    ]


def test_keyword_returns_matching_citations_with_their_own_statuses() -> None:
    first = NormEntry("TEST-A", "Steel edition", (), "KZ", "verified", "Reviewer")
    second = NormEntry("Steel TEST-B", None, None, "KZ", "unverified", None)
    register = {
        (entry.jurisdiction, entry.designation): entry for entry in (first, second)
    }

    matches = search(register, "STEEL")

    assert matches != "UNKNOWN"
    assert [
        (match["designation"], match["verification_status"]) for match in matches
    ] == [
        ("TEST-A", "VERIFIED"),
        ("Steel TEST-B", "UNKNOWN"),
    ]


def test_jurisdiction_keyword_returns_pack_citations() -> None:
    matches = search(load_register(KZ_REGISTER), "kz")

    assert matches != "UNKNOWN"
    assert len(matches) == 2
    assert {match["jurisdiction"] for match in matches} == {"KZ"}


@pytest.mark.parametrize("query", ["", "   ", "СП РК 3.02-101-2099"])
def test_unknown_query_returns_unknown(query: str) -> None:
    assert search(load_register(KZ_REGISTER), query) == "UNKNOWN"


def test_unavailable_register_returns_unknown(tmp_path: Path) -> None:
    assert search(load_register(tmp_path / "missing.yaml"), "steel") == "UNKNOWN"
