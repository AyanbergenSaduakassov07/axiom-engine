import io

import ezdxf
import pytest

from app.dxf import to_dxf
from app.ifc import schema_errors, to_ifc
from app.model import OperationError, apply, stair_steps

OPS = [
    {"op": "level.create", "id": "L1", "height": 3},
    {"op": "level.create", "id": "L2"},
    {"op": "grid.create", "id": "gA", "name": "A", "start": [0, 0], "end": [8, 0]},
    {"op": "grid.create", "id": "g1", "name": "1", "start": [0, 0], "end": [0, 6]},
    {"op": "wall.create", "id": "w", "level": "L1", "start": [0, 0], "end": [4, 0]},
    {"op": "door.create", "id": "d", "wall": "w", "offset": 0.5},
    {"op": "column.create", "id": "c", "level": "L1", "at": [2, 1], "depth": 0.6},
    {"op": "beam.create", "id": "b", "level": "L1", "start": [0, 0], "end": [6, 0]},
    {"op": "stair.create", "id": "s", "level": "L1", "start": [1, 2], "end": [5.8, 2]},
]


def doc(*more):
    return apply({"elements": {}}, [*OPS, *more])


def test_stair_requires_a_level_above_its_base() -> None:
    lower = {"op": "level.create", "id": "L0"}
    upper = {"op": "level.create", "id": "L1"}
    stair = {
        "op": "stair.create",
        "id": "s",
        "level": "L0",
        "start": [0, 0],
        "end": [4.8, 0],
    }
    model = apply({"elements": {}}, [lower, stair, upper])
    assert model["elements"]["s"]["level"] == "L0"

    with pytest.raises(
        OperationError, match="stair on level 'L1' needs an existing level above"
    ):
        apply({"elements": {}}, [lower, upper, {**stair, "level": "L1"}])
    with pytest.raises(
        OperationError, match="stair on level 'L0' needs an existing level above"
    ):
        apply(model, [{"op": "element.delete", "id": "L1"}])


def test_stair_steps_follow_the_level_height():
    risers, going = stair_steps(3.0, 4.8)
    assert risers == 16 and 3.0 / risers <= 0.19 and going == pytest.approx(0.3)
    with pytest.raises(OperationError, match="between"):
        doc(
            {
                "op": "stair.create",
                "id": "s2",
                "level": "L1",
                "start": [0, 4],
                "end": [2, 4],
            }
        )


def test_rotate_turns_points_columns_and_keeps_offsets():
    turn = [
        {"op": "element.rotate", "id": i, "centre": [0, 0], "angle": 90}
        for i in ("w", "c", "s")
    ]
    e = doc(*turn)["elements"]
    assert e["w"]["start"] == [0, 0] and e["w"]["end"] == [0, 4]
    assert e["d"]["offset"] == 0.5
    assert e["c"]["at"] == [-1, 2] and e["c"]["angle"] == 90
    assert e["s"]["end"] == [-2, 5.8]


def test_mirrored_copy_puts_the_door_at_the_mirrored_place():
    e = doc(
        {"op": "element.mirror", "id": "w", "axis": [[5, 0], [5, 1]], "new_id": "w2"}
    )["elements"]
    # endpoints swap, so the swing stays on the mirrored side of the wall
    assert e["w2"]["start"] == [6, 0] and e["w2"]["end"] == [10, 0]
    (copy,) = [v for v in e.values() if v.get("wall") == "w2"]
    # original door spans x 0.5..1.4, its image 8.6..9.5
    assert e["w2"]["start"][0] + copy["offset"] == pytest.approx(8.6)
    assert e["w"]["end"] == [4, 0] and e["d"]["offset"] == 0.5


def test_mirror_in_place():
    e = doc(
        {"op": "element.mirror", "id": "w", "axis": [[0, 0], [0, 1]]},
        {"op": "element.mirror", "id": "c", "axis": [[0, 0], [1, 1]]},
    )["elements"]
    assert e["w"]["start"] == [-4, 0] and e["w"]["end"] == [0, 0]
    assert e["d"]["offset"] == pytest.approx(2.6)
    assert e["c"]["at"] == [1, 2] and e["c"]["angle"] == 90


def test_refusals():
    for op in (
        {"op": "element.rotate", "id": "d", "centre": [0, 0], "angle": 90},
        {"op": "element.mirror", "id": "w", "axis": [[1, 1], [1, 1]]},
        {"op": "element.mirror", "id": "w", "axis": [[0, 0], [0, 1]], "new_id": "c"},
        {"op": "element.rotate", "id": "b", "centre": [300, 300], "angle": 180},
        {"op": "element.set", "id": "d", "width": 0.2},
        {"op": "element.set", "id": "s", "width": 0.5},
        {"op": "element.set", "id": "b", "width": 2.5},
    ):
        with pytest.raises(OperationError):
            doc(op)
    assert (
        doc({"op": "element.set", "id": "b", "width": 0.2})["elements"]["b"]["width"]
        == 0.2
    )


def test_wall_move_does_not_stretch_a_stair():
    e = doc(
        {
            "op": "stair.create",
            "id": "s2",
            "level": "L1",
            "start": [0, 0],
            "end": [4.8, 0],
        },
        {"op": "wall.move", "id": "w", "dx": 0, "dy": 1},
    )["elements"]
    assert e["s2"]["start"] == [0, 0]


def test_beams_stairs_and_grid_reach_ifc_and_dxf():
    model = doc({"op": "element.rotate", "id": "c", "centre": [2, 1], "angle": 30})
    building = to_ifc("p", "P", model)
    ifc = building.model
    assert not schema_errors(building)
    assert len(ifc.by_type("IfcBeam")) == 1 and len(ifc.by_type("IfcStair")) == 1
    (grid,) = ifc.by_type("IfcGrid")
    assert [a.AxisTag for a in grid.UAxes] == ["1"]
    assert [a.AxisTag for a in grid.VAxes] == ["A"]
    drawing = ezdxf.read(io.StringIO(to_dxf(model).decode()))
    msp = drawing.modelspace()
    assert len(msp.query('LWPOLYLINE[layer=="S-BEAM"]')) == 1
    assert len(msp.query('LWPOLYLINE[layer=="A-STRS"]')) == 1
    assert not drawing.audit().errors


@pytest.mark.parametrize("names", [["A"], ["A", "B"]])
def test_parallel_only_axes_still_export(names):
    ops = [{"op": "level.create", "id": "L1"}] + [
        {"op": "grid.create", "id": n, "name": n, "start": [0, i], "end": [5, i]}
        for i, n in enumerate(names)
    ]
    building = to_ifc("p", "P", apply({"elements": {}}, ops))
    assert not schema_errors(building)
    # IfcGrid needs two axis families, so a lone axis cannot be written
    assert len(building.model.by_type("IfcGrid")) == (len(names) > 1)


def test_saved_top_level_stair_does_not_block_other_edits() -> None:
    saved = {
        "elements": {
            "L1": {"type": "level", "height": 3.0},
            "s": {"type": "stair", "level": "L1", "start": [1, 2], "end": [5.8, 2], "width": 1.2},
        }
    }
    wall = {"op": "wall.create", "id": "w", "level": "L1", "start": [0, 0], "end": [4, 0]}
    assert "w" in apply(saved, [wall])["elements"]
    with pytest.raises(OperationError, match="needs an existing level above"):
        apply(saved, [{**wall, "op": "stair.create", "id": "s2", "start": [1, 3], "end": [5.8, 3]}])
    moved = {**wall, "op": "stair.create", "id": "s", "start": [1, 3], "end": [5.8, 3]}
    with pytest.raises(OperationError, match="needs an existing level above"):
        apply(saved, [{"op": "element.delete", "id": "s"}, moved])
