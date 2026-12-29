import io

import ezdxf
import pytest

from app.dxf import to_dxf
from app.ifc import schema_errors, to_ifc
from app.model import apply
from app.store import Refused, Store

OPS = [
    {"op": "level.create", "id": "L1"},
    {"op": "grid.create", "id": "g1", "name": "A", "start": [0, 0], "end": [8, 0]},
    {"op": "column.create", "id": "c1", "level": "L1", "at": [0, 0]},
    {"op": "wall.create", "id": "w", "level": "L1", "start": [0, 0], "end": [4, 0]},
    {"op": "door.create", "id": "d", "wall": "w", "offset": 1},
]


def test_columns_and_axes_reach_ifc_and_dxf():
    doc = apply({"elements": {}}, OPS)
    building = to_ifc("p", "P", doc)
    assert len(building.model.by_type("IfcColumn")) == 1
    assert not schema_errors(building)
    drawing = ezdxf.read(io.StringIO(to_dxf(doc).decode()))
    assert len(drawing.modelspace().query('LWPOLYLINE[layer=="S-COLS"]')) == 1
    assert len(drawing.modelspace().query('CIRCLE[layer=="A-GRID"]')) == 1


def test_move_and_copy_keep_openings_with_their_wall():
    doc = apply({"elements": {}}, OPS)
    moved = apply(doc, [{"op": "element.move", "id": "c1", "dx": 1, "dy": 2}])
    assert moved["elements"]["c1"]["at"] == [1.0, 2.0]
    copied = apply(
        doc, [{"op": "element.copy", "id": "w", "new_id": "w2", "dx": 0, "dy": 3}]
    )
    hosted = [e for e in copied["elements"].values() if e.get("wall") == "w2"]
    assert len(hosted) == 1 and copied["elements"]["w2"]["start"] == [0.0, 3.0]
    with pytest.raises(ValueError):
        apply(doc, [{"op": "element.move", "id": "d", "dx": 1, "dy": 0}])


def test_redo_walks_forward_and_ends_after_a_new_change(tmp_path):
    store = Store(tmp_path)
    pid = store.create_project("H")

    def add(level):
        head = store.project(pid)["head"]
        p = store.propose(pid, head, [{"op": "level.create", "id": level}], "a", "")
        store.approve(p["id"], p["digest"], "human")

    def now():
        return list(store.project(pid)["model"]["elements"])

    add("L1")
    add("L2")
    add("L3")
    store.undo(pid, 3, "human")
    store.undo(pid, 4, "human")
    store.redo(pid, 5, "human")
    store.redo(pid, 6, "human")
    assert now() == ["L1", "L2", "L3"]
    with pytest.raises(Refused):
        store.redo(pid, 7, "human")
    store.undo(pid, 7, "human")
    add("L9")
    with pytest.raises(Refused):
        store.redo(pid, store.project(pid)["head"], "human")
