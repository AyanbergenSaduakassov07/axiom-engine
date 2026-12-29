"""Regressions for the stage-1 review."""

import json
import sqlite3

import ifcopenshell
import pytest
from test_core import built

from app import model
from app.store import Refused


def approve(store, pid, base, ops):
    p = store.propose(pid, base, ops, "agent")
    return store.approve(p["id"], p["digest"], "human")


def ifc(store, pid):
    return ifcopenshell.file.from_string(store.export_ifc(pid).decode())


def test_levels_stack_in_creation_order_with_names_and_stable_ids(store):
    pid = store.create_project("H")
    approve(
        store,
        pid,
        0,
        [
            {"op": "level.create", "id": "ground", "height": 4},
            {"op": "level.create", "id": "first"},
        ],
    )
    a, b = ifc(store, pid), ifc(store, pid)
    levels = {s.Name: s.Elevation for s in a.by_type("IfcBuildingStorey")}
    assert levels == {"ground": 0, "first": 4}
    for cls in ("IfcProject", "IfcBuildingStorey"):
        assert [e.GlobalId for e in a.by_type(cls)] == [
            e.GlobalId for e in b.by_type(cls)
        ]


def test_wall_names_export(store):
    pid = built(store)
    approve(
        store,
        pid,
        1,
        [{"op": "property.set", "id": "mid", "name": "name", "value": "Core wall"}],
    )
    assert "Core wall" in [w.Description for w in ifc(store, pid).by_type("IfcWall")]


def test_altered_stored_proposal_is_refused(store):
    pid = built(store)
    p = store.propose(pid, 1, [{"op": "element.delete", "id": "w1"}], "agent")
    with sqlite3.connect(store.path) as db:
        empty = json.dumps({"elements": {}})
        db.execute("UPDATE proposal SET result=? WHERE id=?", (empty, p["id"]))
    with pytest.raises(Refused, match="altered"):
        store.approve(p["id"], p["digest"], "human")


def test_moving_a_joined_wall_keeps_openings_in_place(store):
    pid = built(store)
    p = store.propose(
        pid, 1, [{"op": "wall.move", "id": "west", "dx": -1, "dy": 0}], "agent"
    )
    assert p["result"]["elements"]["w1"]["offset"] == 2
    assert "w1" in p["diff"]["changed"]


def test_wall_move_does_not_drag_near_misses():
    doc = model.apply(
        model.empty(),
        [
            {"op": "level.create", "id": "L"},
            {
                "op": "wall.create",
                "id": "long",
                "level": "L",
                "start": [0, 0],
                "end": [20, 0],
            },
            {
                "op": "wall.create",
                "id": "near",
                "level": "L",
                "start": [10, 0.09],
                "end": [10, 3],
            },
        ],
    )
    moved = model.apply(doc, [{"op": "wall.move", "id": "long", "dx": 0, "dy": -1}])
    assert moved["elements"]["near"]["start"] == [10, 0.09]


@pytest.mark.parametrize(
    "points", [[[0, 0]] * 3, [[0, 0], [1, 0], [2, 0]], [[0, 0], [2, 2], [2, 0], [0, 2]]]
)
def test_degenerate_outlines_are_refused(points):
    ops = [
        {"op": "level.create", "id": "L"},
        {"op": "slab.create", "id": "s", "level": "L", "points": points},
    ]
    with pytest.raises(model.OperationError, match="outline"):
        model.apply(model.empty(), ops)


def test_deleting_a_used_level_refuses_cleanly(store):
    pid = built(store)
    with pytest.raises(model.OperationError, match="level"):
        store.propose(pid, 1, [{"op": "element.delete", "id": "L1"}], "agent")
