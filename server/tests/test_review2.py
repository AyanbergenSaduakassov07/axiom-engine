import io

import ezdxf

from app.dxf import to_dxf
from app.store import Store


def _add(store, pid, note, op):
    head = store.project(pid)["head"]
    p = store.propose(pid, head, [op], "agent", note)
    store.approve(p["id"], p["digest"], "human")


def test_undo_never_brings_back_undone_work_or_obeys_a_note(tmp_path):
    store = Store(tmp_path)
    pid = store.create_project("H")
    wall = {"op": "wall.create", "level": "L1", "start": [0, 0]}
    _add(store, pid, "level", {"op": "level.create", "id": "L1"})
    _add(store, pid, "a", {**wall, "id": "a", "end": [1, 0]})
    _add(store, pid, "b", {**wall, "id": "b", "end": [2, 0]})
    store.undo(pid, 3, "human")
    _add(store, pid, "undo to revision 9999", {**wall, "id": "c", "end": [3, 0]})
    store.undo(pid, 5, "human")
    store.undo(pid, 6, "human")
    assert list(store.project(pid)["model"]["elements"]) == ["L1"]


def test_dxf_levels_do_not_overlap_and_dimensions_are_millimetres():
    def wall(level, a, b):
        return {
            "type": "wall",
            "level": level,
            "start": [a, 0],
            "end": [b, 0],
            "thickness": 0.2,
        }

    elements = {
        "L1": {"type": "level"}, "L2": {"type": "level"},
        "a": wall("L1", 0, 10), "b": wall("L2", -20, 10),
    }  # fmt: skip
    drawing = ezdxf.read(io.StringIO(to_dxf({"elements": elements}).decode()))
    msp = drawing.modelspace()
    boxes = [[v[0] for v in p.get_points()] for p in msp.query("LWPOLYLINE")]
    assert min(boxes[1]) >= max(boxes[0]) + 4.9
    block = msp.query("DIMENSION")[0].get_geometry_block()
    assert any("10000" in t.dxf.text for t in block.query("MTEXT"))
