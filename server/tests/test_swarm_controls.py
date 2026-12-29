import json
import sys
import time

import pytest
from fastapi.testclient import TestClient

from app import providers
from app.main import create_app
from app.runner import AgentRun, Connection
from app.store import Store

PID = "a" * 32
TASK = {"title": "Walls", "prompt": "Add walls", "complexity": "small"}


@pytest.fixture(autouse=True)
def fake_agent(monkeypatch):
    """No real model: a child process that answers with a two-task plan and 100 tokens."""
    plan = (
        "```json\n" + json.dumps({"tasks": [TASK, {**TASK, "title": "Roof"}]}) + "\n```"
    )
    block = {"type": "text", "text": plan}
    lines = [
        {"type": "assistant", "message": {"content": [block]}},
        {"type": "result", "usage": {"input_tokens": 90, "output_tokens": 10}},
    ]
    script = f"print({chr(10).join(json.dumps(x) for x in lines)!r})"
    calls = []

    def command(*args):
        calls.append(args)
        return [sys.executable, "-c", script]

    monkeypatch.setattr(providers, "command", command)
    monkeypatch.setattr(
        providers, "catalog", lambda: {p: [] for p in ("claude", "codex", "api", "mcp")}
    )
    return calls


def wait(run):
    for _ in range(500):
        if not run.running and not run.reader.is_alive():
            return
        time.sleep(0.01)
    raise AssertionError("the fake agent did not finish")


def planned(tmp_path):
    run = AgentRun(tmp_path)
    run.make_plan(PID, "a house", Connection())
    wait(run)
    return run


@pytest.mark.parametrize("cap", [{"max_tasks": 1}, {"max_tokens": 150}])
def test_no_task_starts_past_the_spending_cap(tmp_path, cap):
    run = planned(tmp_path)
    run.run_task(PID, 0, Connection(), **cap)
    wait(run)
    with pytest.raises(ValueError, match="spending cap"):
        run.run_task(PID, 1, Connection(), **cap)
    assert run.plan[1]["status"] == "queued"
    run.run_task(PID, 1, Connection())  # no cap: goes on
    wait(run)


def test_a_new_plan_starts_the_count_again(tmp_path):
    run = planned(tmp_path)
    run.run_task(PID, 0, Connection(), max_tasks=1)
    wait(run)
    run.make_plan(PID, "again", Connection())
    wait(run)
    run.run_task(PID, 0, Connection(), max_tasks=1)
    wait(run)


def test_edited_queued_tasks_keep_launched_ones_and_set_the_model(tmp_path, fake_agent):
    run = planned(tmp_path)
    run.run_task(PID, 0, Connection())
    wait(run)
    new = {**TASK, "title": "Door", "model": "opus", "effort": "max"}
    run.edit_plan(PID, 1, [new], Connection())
    assert [t["title"] for t in run.plan] == ["Walls", "Door"]
    run.run_task(PID, 1, Connection())
    wait(run)
    provider, model, *_, effort = fake_agent[-1]
    assert (provider, model, effort) == ("claude", "opus", "max")


def test_bad_edits_are_refused_and_change_nothing(tmp_path):
    run = planned(tmp_path)
    before = run.plan
    for done, tasks in (
        (0, [{**TASK, "model": "--dangerous"}]),
        (0, [{**TASK, "effort": "huge"}]),
        (0, [{**TASK, "prompt": "  "}]),
        (0, [{**TASK, "provider": "nobody", "model": "m"}]),
        (0, [TASK] * 11),
        (1, [TASK]),  # the client saw another plan
    ):
        with pytest.raises(ValueError):
            run.edit_plan(PID, done, tasks, Connection())
    with pytest.raises(ValueError):
        run.edit_plan("b" * 32, 0, [TASK], Connection())
    assert run.plan == before


def test_plan_edit_over_http_needs_the_token(tmp_path):
    store = Store(tmp_path)
    pid = store.create_project("H")
    http = TestClient(create_app(store, "secret"))
    body = {"project_id": pid, "done": 0, "tasks": []}
    assert http.post("/api/agent/plan/edit", json=body).status_code == 401
    headers = {"x-axiom-token": "secret"}
    # nothing has been planned for this project
    assert (
        http.post("/api/agent/plan/edit", json=body, headers=headers).status_code == 409
    )


def test_chat_survives_a_restart_and_reset_clears_it(tmp_path):
    run = AgentRun(tmp_path)
    run.start(PID, "add a wall", Connection())
    wait(run)
    again = AgentRun(tmp_path)
    assert again.lines == run.lines and again.lines[0]["text"] == "add a wall"
    again.start(PID, "and a door", Connection())  # the first message must not wipe it
    wait(again)
    assert "add a wall" in [x["text"] for x in AgentRun(tmp_path).lines]
    again.reset()
    assert AgentRun(tmp_path).lines == []


def test_the_api_key_is_never_stored(tmp_path):
    key = "sk-test-0123456789"
    using = Connection(
        provider="api", model="m", base_url="https://example.com/v1", api_key=key
    )
    run = AgentRun(tmp_path)
    run.start(PID, f"my key is {key}", using)
    wait(run)
    assert key not in json.dumps(run.lines)
    assert all(key.encode() not in f.read_bytes() for f in tmp_path.iterdir())
