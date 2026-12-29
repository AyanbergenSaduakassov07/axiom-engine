import subprocess
import threading
import time

import pytest

from app import providers, quota
from app.model import OperationError, apply

BASE = [
    {"op": "level.create", "id": "L1"},
    {"op": "wall.create", "id": "w", "level": "L1", "start": [0, 0], "end": [4, 0]},
    {"op": "door.create", "id": "d", "wall": "w", "offset": 0.5},
    {"op": "column.create", "id": "c", "level": "L1", "at": [1, 1]},
    {"op": "slab.create", "id": "s", "level": "L1", "points": [[0, 0], [4, 0], [4, 4]]},
    {"op": "grid.create", "id": "g1", "name": "1", "start": [0, 0], "end": [0, 6]},
    {"op": "grid.create", "id": "gA", "name": "A", "start": [0, 0], "end": [6, 0]},
]


def doc(*more):
    return apply({"elements": {}}, [*BASE, *more])["elements"]


@pytest.mark.parametrize(
    ("eid", "values"),
    [("c", {"height": 0.3}), ("c", {"width": 4}), ("w", {"thickness": 1.8})],
)
def test_set_obeys_the_create_limits(eid, values):
    with pytest.raises(OperationError):
        doc({"op": "element.set", "id": eid, **values})


def test_set_allows_what_create_allows():
    assert (
        doc({"op": "element.set", "id": "s", "thickness": 1.8})["s"]["thickness"] == 1.8
    )
    turned = {"op": "element.rotate", "id": "c", "centre": [0, 0], "angle": 30}
    named = {"op": "property.set", "id": "c", "name": "name", "value": "Post"}
    edit = {"op": "element.set", "id": "c", "height": 2}
    assert doc(turned, named, edit)["c"]["height"] == 2


def test_copied_openings_get_valid_ids():
    long = "n" * 64
    copy = {"op": "element.copy", "id": "w", "dx": 0, "dy": 2, "new_id": long}
    elements = doc(copy)
    (opening,) = [k for k, v in elements.items() if v.get("wall") == long]
    assert len(opening) <= 64
    # a second long id with the same beginning must not collide
    other = {**copy, "dy": 4, "new_id": "n" * 63 + "m"}
    assert len(doc(copy, other)) == len(elements) + 2


def test_a_copied_axis_gets_its_own_name():
    elements = doc(
        {"op": "element.copy", "id": "g1", "dx": 3, "dy": 0, "new_id": "g2"},
        {"op": "element.mirror", "id": "gA", "axis": [[0, 2], [1, 2]], "new_id": "gB"},
    )
    assert elements["g2"]["name"] == "2" and elements["gB"]["name"] == "B"


@pytest.mark.parametrize("eid", ["w", "c"])
def test_repeated_moves_cannot_leave_the_model_area(eid):
    op = "wall.move" if eid == "w" else "element.move"
    move = {"op": op, "id": eid, "dx": 200, "dy": 0}
    with pytest.raises(OperationError, match="model area"):
        doc(move, move)


def test_extra_model_columns_are_ignored(monkeypatch):
    monkeypatch.setattr(providers, "_ask", lambda *_: "a\tA\tdefault\nb\tB\n")
    assert [(m["id"], m["label"]) for m in providers.antigravity_models()] == [
        ("a", "A"),
        ("b", "B"),
    ]


def test_concurrent_first_calls_ask_each_tool_once(monkeypatch):
    asked = []

    def slow(*command):
        asked.append(command)
        time.sleep(0.05)
        return ""

    monkeypatch.setattr(providers, "_ask", slow)
    providers.catalog.cache_clear()
    threads = [threading.Thread(target=providers.catalog) for _ in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    providers.catalog.cache_clear()
    assert len(asked) == 2


@pytest.mark.parametrize("error", [TypeError, AttributeError, OverflowError])
def test_one_unreadable_quota_does_not_hide_the_other(monkeypatch, error):
    def broken():
        raise error("odd reply")

    monkeypatch.setattr(quota, "claude_quota", broken)
    monkeypatch.setattr(quota, "codex_quota", list)
    assert quota.quota(fresh=True) == {"claude": [], "codex": []}


def test_quota_runs_claude_isolated(monkeypatch):
    seen = {}

    def run(command, **options):
        seen.update(options, command=command)
        return subprocess.CompletedProcess(command, 0, "")

    monkeypatch.setenv("SOME_SECRET", "x")
    monkeypatch.setattr(quota.shutil, "which", lambda name: name)
    monkeypatch.setattr(quota.subprocess, "run", run)
    quota.claude_quota()
    command = seen["command"]
    assert command[command.index("--setting-sources") + 1] == ""
    assert "SOME_SECRET" not in seen["env"] and "axiom-quota-" in seen["cwd"]
