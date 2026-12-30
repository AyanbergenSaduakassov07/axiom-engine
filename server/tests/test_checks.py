import json
import subprocess
from pathlib import Path

import pytest

from app import checks
from app.checks import check, new_findings

FAIL = {"rule": "R1", "status": "fail", "element": "Door", "message": "too narrow"}
NOTHING = [{}, {"not_evaluated": 224}, {"not_evaluated": 200, "insufficient_data": 24}, {"error": 1, "not_evaluated": 223}]


def checker(tmp_path, monkeypatch, answer):
    """A fake Axiom BIM: `answer` maps the model bytes to (counts, findings)."""
    (tmp_path / "src" / "axiom" / "rules" / "kz_norms").mkdir(parents=True)
    monkeypatch.setenv("AXIOM_BIM_DIR", str(tmp_path))

    def run(command, **_):
        counts, findings = answer(Path(command[-2]).read_bytes())
        out = {"rules": sum(counts.values()), "counts": counts, "findings": findings}
        return subprocess.CompletedProcess(command, 0, json.dumps(out), "")

    monkeypatch.setattr(checks.subprocess, "run", run)


@pytest.mark.parametrize("counts", NOTHING)
def test_a_check_that_evaluated_nothing_is_unknown(tmp_path, monkeypatch, counts):
    checker(tmp_path, monkeypatch, lambda ifc: (counts, []))
    for result in (check(b"m", "school"), new_findings(b"m", None, "school")):
        assert result["status"] == "unavailable" and result["verdict"] == "UNKNOWN"
        assert result["counts"] == counts
        assert "new_total" not in result


def test_a_head_that_evaluated_nothing_hides_no_new_problem(tmp_path, monkeypatch):
    answers = {b"head": ({"not_evaluated": 1}, []), b"new": ({"fail": 1}, [FAIL])}
    checker(tmp_path, monkeypatch, answers.__getitem__)
    result = new_findings(b"new", b"head", "school")
    assert result["status"] == "done" and result["new"] == [FAIL]


def test_missing_checker_is_unavailable_never_a_pass(tmp_path, monkeypatch):
    monkeypatch.setenv("AXIOM_BIM_DIR", str(tmp_path))
    result = check(b"", "residential")
    assert result["status"] == "unavailable"
    assert "counts" not in result


def test_unknown_building_use_is_refused():
    with pytest.raises(ValueError, match="building_use"):
        check(b"", "castle")
