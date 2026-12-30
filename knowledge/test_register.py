import json
from pathlib import Path

import pytest

from knowledge.register import load_register, verification_status

KZ_REGISTER = Path(__file__).parent / "kz" / "register.yaml"


@pytest.fixture
def entry() -> dict[str, object]:
    return {
        "designation": "TEST-DOCUMENT",
        "edition": "test edition",
        "amendments": [],
        "jurisdiction": "test",
        "status": "verified",
        "verifier": "test verifier",
    }


def test_kz_pack_starts_unverified() -> None:
    entries = load_register(KZ_REGISTER)
    assert set(entries) == {("KZ", "СП РК 3.02-101-2012"), ("KZ", "No. 253-VIII")}
    for jurisdiction, designation in entries:
        assert verification_status(entries, jurisdiction, designation) == "UNKNOWN"


@pytest.mark.parametrize(
    ("status", "expected"), [("verified", "VERIFIED"), ("unverified", "UNKNOWN")]
)
def test_exact_match_still_requires_verification(
    tmp_path: Path, entry: dict[str, object], status: str, expected: str
) -> None:
    path = tmp_path / "register.yaml"
    path.write_text(
        json.dumps({"entries": [{**entry, "status": status}]}), encoding="utf-8"
    )

    entries = load_register(path)

    assert verification_status(entries, "test", "TEST-DOCUMENT") == expected
    assert verification_status(entries, "other", "TEST-DOCUMENT") == "UNKNOWN"
    assert verification_status(entries, "test", "MISSING") == "UNKNOWN"


def test_missing_register_is_unknown(tmp_path: Path) -> None:
    entries = load_register(tmp_path / "missing.yaml")
    assert verification_status(entries, "test", "TEST-DOCUMENT") == "UNKNOWN"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("edition", None),
        ("amendments", None),
        ("amendments", "none"),
        ("verifier", " "),
        ("verifier", "TBD"),
        ("edition", "unknown"),
        ("status", "pending"),
        ("designation", ""),
        ("jurisdiction", None),
    ],
)
def test_invalid_entry_closes_entire_pack(
    tmp_path: Path, entry: dict[str, object], field: str, value: object
) -> None:
    invalid = {**entry, "designation": "INVALID", field: value}
    path = tmp_path / "register.yaml"
    path.write_text(json.dumps({"entries": [entry, invalid]}), encoding="utf-8")

    entries = load_register(path)

    assert verification_status(entries, "test", "TEST-DOCUMENT") == "UNKNOWN"


@pytest.mark.parametrize(
    "invalid_entries",
    [
        "[",
        "{}",
        '{"entries": [], "entries": []}',
        '{"entries": [{"designation": "missing required fields"}]}',
    ],
)
def test_malformed_register_is_unknown(tmp_path: Path, invalid_entries: str) -> None:
    path = tmp_path / "register.yaml"
    path.write_text(invalid_entries, encoding="utf-8")
    assert load_register(path) == {}


def test_duplicate_designation_is_unknown(
    tmp_path: Path, entry: dict[str, object]
) -> None:
    path = tmp_path / "register.yaml"
    path.write_text(json.dumps({"entries": [entry, entry]}), encoding="utf-8")
    assert load_register(path) == {}
