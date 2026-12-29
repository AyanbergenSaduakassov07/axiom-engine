import pytest
from fakes import plan, use, wait

from app import checks
from app.runner import AgentRun, Connection

FINDING = {"rule": "R1", "status": "fail", "element": "Level", "message": "too low"}


def stub(monkeypatch, result):
    def check(ifc, use, limit=None):
        return result(ifc)

    monkeypatch.setattr(checks, "check", check)


def done(*findings):
    return {"status": "done", "findings": list(findings), "counts": {}, "note": "draft"}


def run_one(store, monkeypatch, building_use="residential"):
    calls = use(monkeypatch, store.path.parent)
    pid = store.create_project("H")
    run = AgentRun(store.path.parent)
    plan(run, pid)
    run.run_task(pid, 0, Connection(building_use=building_use))
    wait(run)
    proposals = list(reversed(store.project(pid)["proposals"]))  # oldest first
    return calls, run, pid, proposals


def test_one_retry_then_human(store, monkeypatch):
    stub(monkeypatch, lambda ifc: done(FINDING))
    calls, run, pid, proposals = run_one(store, monkeypatch)
    assert len(calls) == 2
    assert [p["state"] for p in proposals] == ["REJECTED", "AWAITING_APPROVAL"]
    assert proposals[1]["checks"]["new"] == [FINDING]
    assert run.state()["plan"][0]["status"] == "waiting"
    assert store.project(pid)["head"] == 0  # nothing applied
    rejected = [e for e in store.events(pid) if e["kind"] == "rejected"]
    assert [e["actor"] for e in rejected] == ["check"]
    assert run.spent["tasks"] == 1
    assert store.verify_events() is None


def test_unavailable_is_unknown_and_not_retried(store, monkeypatch):
    stub(monkeypatch, lambda ifc: checks.unavailable("no checker"))
    calls, _, _, [p] = run_one(store, monkeypatch)
    assert len(calls) == 1 and p["state"] == "AWAITING_APPROVAL"
    assert (
        p["checks"]["status"] == "unavailable" and p["checks"]["verdict"] == "UNKNOWN"
    )


def test_a_checker_that_crashes_is_unknown(store, monkeypatch):
    def crash(ifc):
        raise KeyError("rules")

    stub(monkeypatch, crash)
    calls, _, _, [p] = run_one(store, monkeypatch)
    assert len(calls) == 1 and p["checks"]["verdict"] == "UNKNOWN"


@pytest.mark.parametrize(("building_use", "checked"), [("", False), ("school", True)])
def test_checked_only_when_a_building_use_is_set(
    store, monkeypatch, building_use, checked
):
    stub(monkeypatch, lambda ifc: done())
    calls, _, _, [p] = run_one(store, monkeypatch, building_use)
    assert len(calls) == 1 and bool(p["checks"]) is checked


def test_findings_already_at_head_are_not_sent_back(store, monkeypatch):
    stub(monkeypatch, lambda ifc: done(FINDING))
    pid = store.create_project("H")
    ops = [{"op": "level.create", "id": "L"}]
    first = store.propose(pid, 0, ops, "human")
    store.approve(first["id"], first["digest"], "human")
    calls = use(monkeypatch, store.path.parent)
    run = AgentRun(store.path.parent)
    run.start(pid, "add a level", Connection(building_use="school"))
    wait(run)
    p = store.project(pid)["proposals"][0]
    assert len(calls) == 1 and p["checks"]["new"] == []


def test_an_unknown_building_use_is_refused():
    with pytest.raises(ValueError):
        Connection(building_use="casino")
