import pytest

from app import model
from app import store as store_module
from app.store import Refused


def rect(level, width=8.0, depth=3.0):
    corners = [(0, 0), (width, 0), (width, depth), (0, depth)]
    sides = ["south", "east", "north", "west"]
    return [
        {"op": "wall.create", "id": s, "level": level, "start": corners[i], "end": corners[(i + 1) % 4],
         "external": True}
        for i, s in enumerate(sides)
    ]  # fmt: skip


HOUSE = [
    {"op": "level.create", "id": "L1"},
    *rect("L1"),
    {"op": "wall.create", "id": "mid", "level": "L1", "start": (4, 0), "end": (4, 3)},
    {"op": "door.create", "id": "d1", "wall": "mid", "offset": 1},
    {"op": "window.create", "id": "w1", "wall": "south", "offset": 1},
    {"op": "space.create", "id": "r1", "level": "L1", "name": "Room 1",
     "points": [(0, 0), (4, 0), (4, 3), (0, 3)]},
    {"op": "space.create", "id": "r2", "level": "L1", "name": "Room 2",
     "points": [(4, 0), (8, 0), (8, 3), (4, 3)]},
    {"op": "slab.create", "id": "floor", "level": "L1", "points": [(0, 0), (8, 0), (8, 3), (0, 3)]},
]  # fmt: skip


def built(store):
    pid = store.create_project("House")
    p = store.propose(pid, 0, HOUSE, "agent")
    store.approve(p["id"], p["digest"], "human")
    return pid


def test_nothing_changes_until_approval_and_ifc_ids_are_stable(store):
    pid = store.create_project("House")
    p = store.propose(pid, 0, HOUSE, "agent")
    assert store.project(pid)["head"] == 0
    store.approve(p["id"], p["digest"], "human")
    first = store.export_ifc(pid)
    assert store.project(pid)["head"] == 1
    assert b"IFCWALL" in first and b"IFCDOOR" in first
    import ifcopenshell

    def guids(data):
        f = ifcopenshell.file.from_string(data.decode())
        return {e.Name: e.GlobalId for e in f.by_type("IfcWall")}

    assert guids(first) == guids(store.export_ifc(pid))


def test_moving_a_wall_drags_joined_walls_and_rooms(store):
    pid = built(store)
    p = store.propose(
        pid, 1, [{"op": "wall.move", "id": "east", "dx": 0.5, "dy": 0}], "agent"
    )
    assert p["diff"]["changed"] == ["east", "floor", "north", "r2", "south"]
    assert p["result"]["elements"]["r2"]["points"][1] == [8.5, 0]


def test_altered_digest_stale_base_and_double_apply(store):
    pid = built(store)
    ops = [{"op": "property.set", "id": "d1", "name": "fire_rating", "value": "EI30"}]
    a, b = store.propose(pid, 1, ops, "agent"), store.propose(pid, 1, ops, "agent")
    with pytest.raises(Refused, match="digest"):
        store.approve(a["id"], "0" * 64, "human")
    assert store.approve(a["id"], a["digest"], "human")["applied"] == 2
    assert store.approve(a["id"], a["digest"], "human")["applied"] == 2
    assert store.project(pid)["head"] == 2
    with pytest.raises(Refused, match="STALE"):
        store.approve(b["id"], b["digest"], "human")
    assert store.proposal(b["id"])["state"] == "STALE"
    with pytest.raises(Refused, match="STALE"):
        store.propose(pid, 1, ops, "agent")


def test_undo_keeps_history(store):
    pid = built(store)
    assert store.undo(pid, 1, "human") == 2
    assert store.project(pid)["model"] == model.empty()
    with pytest.raises(Refused):
        store.undo(pid, 1, "human")


def test_proposal_refuses_a_base_that_changes_during_validation(store, monkeypatch):
    pid = store.create_project("House")
    winner = store.propose(pid, 0, [{"op": "level.create", "id": "L1"}], "agent")
    original = store_module.schema_errors

    def validate_and_advance(ifc):
        errors = original(ifc)
        store.approve(winner["id"], winner["digest"], "human")
        return errors

    monkeypatch.setattr(store_module, "schema_errors", validate_and_advance)
    with pytest.raises(Refused, match="STALE"):
        store.propose(pid, 0, [{"op": "level.create", "id": "L2"}], "agent")
    project = store.project(pid)
    assert project["head"] == 1
    assert [proposal["id"] for proposal in project["proposals"]] == [winner["id"]]


@pytest.mark.parametrize(
    "bad",
    [
        {"op": "door.create", "id": "x", "wall": "mid", "offset": 0, "width": 5},
        {"op": "door.create", "id": "x", "wall": "mid", "offset": 1.2},
        {
            "op": "wall.create",
            "id": "x",
            "level": "L1",
            "start": (0, 0),
            "end": (1, 0),
            "thickness": -1,
        },
        {
            "op": "wall.create",
            "id": "x",
            "level": "L1",
            "start": (0, 0),
            "end": (1, 0),
            "colour": "red",
        },
        {"op": "element.delete", "id": "mid"},
        {"op": "run.code", "id": "x"},
    ],
)
def test_bad_operations_are_refused(store, bad):
    pid = built(store)
    with pytest.raises((model.OperationError, Refused)):
        store.propose(pid, 1, [bad], "agent")
