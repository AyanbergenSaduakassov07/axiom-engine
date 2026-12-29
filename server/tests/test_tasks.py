import pytest
from fakes import plan, use, wait

from app.runner import AgentRun, Connection

LEVEL = [{"op": "level.create", "id": "U1"}]


def launched(store, monkeypatch, *script):
    use(monkeypatch, store.path.parent, *script)
    pid = store.create_project("H")
    run = AgentRun(store.path.parent)
    plan(run, pid)
    run.run_task(pid, 0, Connection())
    wait(run)
    return pid, run


def status(run):
    return run.state()["plan"][0]["status"]


def test_hand_edit_does_not_complete_a_task(store, monkeypatch):
    pid, run = launched(store, monkeypatch, "")  # proposes nothing
    edit = store.propose(pid, 0, LEVEL, "human")
    store.approve(edit["id"], edit["digest"], "human")
    assert status(AgentRun(store.path.parent)) == "failed"
    run.retry()
    assert status(run) == "queued"


@pytest.mark.parametrize("decision", ["approve", "reject", "stale"])
def test_task_state_follows_its_proposal(store, monkeypatch, decision):
    pid, run = launched(store, monkeypatch)
    [p] = store.project(pid)["proposals"]
    assert p["run_id"] == run.plan[0]["run_id"]
    assert status(run) == "waiting"
    run.retry()  # a waiting task is never queued again
    assert status(run) == "waiting"
    if decision == "approve":
        store.approve(p["id"], p["digest"], "human")
        assert status(run) == "applied"
    elif decision == "reject":
        store.reject(p["id"], "human")
        assert status(run) == "rejected"
    else:
        axis = {"op": "grid.create", "id": "g", "name": "A", "start": [0, 0]}
        other = store.propose(pid, 0, [{**axis, "end": [5, 0]}], "human")
        store.approve(other["id"], other["digest"], "human")
        assert status(run) == "waiting"  # the human can rebase or dismiss it
        new = store.rebase(p["id"], "human")
        store.reject(new["id"], "human")
        assert status(run) == "rejected"
        store.reject(p["id"], "human")  # dismissing a stale proposal is allowed


def test_run_start_and_end_are_in_the_audit_trail(store, monkeypatch):
    pid, run = launched(store, monkeypatch)
    events = store.events(pid)
    assert [e["kind"] for e in events] == ["run_started", "proposed", "run_ended"]
    assert {e["data"]["run_id"] for e in events} == {run.plan[0]["run_id"]}
    assert events[0]["actor"] == "human" and events[0]["data"]["provider"] == "claude"
    assert events[-1]["data"]["tokens"] == "unknown"
    assert events[-1]["data"]["outcome"] == "ok"
    assert store.verify_events() is None
