import json

import pytest

from app.providers import command, parse, validate
from app.runner import AgentRun, Connection, plan_of
from app.store import Refused, Store


def test_plan_is_read_from_the_last_json_block_and_validated():
    task = {"title": "Walls", "prompt": "Add walls", "complexity": "small"}
    reply = "x\n```json\n" + json.dumps({"tasks": [task]}) + "\n```"
    assert plan_of(reply)[0]["status"] == "queued"
    assert plan_of("no plan") == []
    assert plan_of('```json\n{"tasks":[{"title":"t"}]}\n```') == []


def test_api_address_and_model_are_checked():
    validate("api", "m", "https://example.com/v1")
    validate("api", "m", "http://127.0.0.1:11434/v1")
    for bad in ("http://example.com", "file:///etc/passwd", ""):
        with pytest.raises(ValueError):
            validate("api", "m", bad)
    with pytest.raises(ValueError):
        validate("claude", "--dangerous", "")


def test_codex_runs_read_only_without_a_shell(tmp_path):
    cmd = command("codex", "gpt-x", tmp_path, effort="low")
    assert cmd[cmd.index("-s") + 1] == "read-only"
    assert 'approval_policy="never"' in cmd and "shell_tool" in cmd


def test_bad_tool_input_does_not_break_parsing():
    block = {"type": "tool_use", "name": "x", "input": {"operations": None}}
    assert parse(json.dumps({"type": "assistant", "message": {"content": [block]}}))


def test_task_must_belong_to_the_planned_project(tmp_path):
    with pytest.raises(ValueError):
        AgentRun(tmp_path).run_task("a" * 32, 0, Connection())


def test_old_proposals_go_stale_and_undo_keeps_stepping_back(tmp_path):
    store = Store(tmp_path)
    pid = store.create_project("H")
    ops = [[{"op": "level.create", "id": f"L{i}"}] for i in (1, 2)]
    first = store.propose(pid, 0, ops[0], "a", "")
    other = store.propose(pid, 0, ops[1], "a", "")
    store.approve(first["id"], first["digest"], "human")
    assert store.proposal(other["id"])["state"] == "STALE"
    second = store.propose(pid, 1, ops[1], "a", "")
    store.approve(second["id"], second["digest"], "human")
    store.undo(pid, 2, "human")
    store.undo(pid, 3, "human")
    assert store.project(pid)["model"]["elements"] == {}
    with pytest.raises(Refused):
        store.undo(pid, 4, "human")
