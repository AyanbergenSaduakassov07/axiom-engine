import pytest

from app.checks import check


def test_missing_checker_is_unavailable_never_a_pass(tmp_path, monkeypatch):
    monkeypatch.setenv("AXIOM_BIM_DIR", str(tmp_path))
    result = check(b"", "residential")
    assert result["status"] == "unavailable"
    assert "counts" not in result


def test_unknown_building_use_is_refused():
    with pytest.raises(ValueError, match="building_use"):
        check(b"", "castle")
