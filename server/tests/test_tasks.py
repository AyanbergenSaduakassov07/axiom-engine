import json

import pytest
from fakes import plan, use, wait

from app.runner import AgentRun, Connection, plan_of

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


def task(tid, *waits, **more):
    base = {"title": tid, "prompt": "Add walls", "complexity": "small"}
    return {**base, "id": tid, "depends_on": list(waits), **more}


def reply(*tasks):
    return "```json\n" + json.dumps({"tasks": list(tasks)}) + "\n```"


def chained(store, monkeypatch, *tasks, script=""):
    """A project whose plan is `tasks`; the fake agent does what `script` says."""
    use(monkeypatch, store.path.parent, *([script] if script is not None else []))
    pid = store.create_project("H")
    run = AgentRun(store.path.parent)
    run.plan, run.plan_project = plan_of(reply(*tasks)), pid
    return pid, run


def launch(run, pid, index):
    run.run_task(pid, index, Connection())
    wait(run)


def test_the_planner_declares_dependencies():
    plan = plan_of(reply(task("t1"), task("t2", "t1")))
    assert [(t["id"], t["depends_on"]) for t in plan] == [("t1", []), ("t2", ["t1"])]
    bare = {"title": "a", "prompt": "b", "complexity": "small"}
    assert [t["id"] for t in plan_of(reply(bare, {**bare, "id": "t1"}))] == ["t2", "t1"]


@pytest.mark.parametrize(
    "tasks",
    [
        [task("t1", "t9")],  # unknown
        [task("t1", "t1")],  # itself
        [task("t1", "t2"), task("t2", "t1")],  # cycle
        [task("t1"), task("t1")],  # which one?
        [task("t 1")],
    ],
)
def test_a_plan_with_bad_dependencies_is_refused(tasks):
    assert plan_of(reply(*tasks)) == []


def test_blocked_task_does_not_start(store, monkeypatch):
    pid, run = chained(store, monkeypatch, task("t1"), task("t2", "t1"), script=None)
    with pytest.raises(ValueError, match="waits for"):
        run.run_task(pid, 1, Connection())
    assert run.plan[1]["status"] == "queued" and run.spent["tasks"] == 0
    launch(run, pid, 0)
    with pytest.raises(ValueError, match="waits for"):  # proposed, not applied
        run.run_task(pid, 1, Connection())
    [p] = store.project(pid)["proposals"]
    store.approve(p["id"], p["digest"], "human")
    launch(run, pid, 1)
    assert run.plan[1]["status"] == "launched"


def test_edits_and_restarts_keep_dependencies(store, monkeypatch):
    pid, run = chained(store, monkeypatch, task("t1"), task("t2", "t1"))
    before = run.plan
    for tasks in (
        [task("t2", "t1")],  # its dependency was deleted
        [task("t2", "t1"), task("t1")],  # moved above its dependency
        [task("t1", "t2"), task("t2", "t1")],
        [task("t1"), task("t1")],
    ):
        with pytest.raises(ValueError):
            run.edit_plan(pid, 0, tasks, Connection())
    assert run.plan == before
    added = {"title": "Roof", "prompt": "Add a roof", "complexity": "small"}
    run.edit_plan(pid, 0, [*before, added], Connection())
    again = AgentRun(store.path.parent)
    assert [t["depends_on"] for t in again.plan] == [[], ["t1"], []]
    assert len({t["id"] for t in again.plan}) == 3


def test_retry_queues_a_failed_task_that_another_waits_for(store, monkeypatch):
    tasks = task("t1"), task("t2"), task("t3", "t1")
    pid, run = chained(store, monkeypatch, *tasks)  # the agent proposes nothing
    launch(run, pid, 0)
    launch(run, pid, 1)
    run.retry()
    assert [t["status"] for t in run.plan] == ["queued", "queued", "queued"]
