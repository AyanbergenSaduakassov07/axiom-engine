import io

import ezdxf
import ifcopenshell.geom
import ifcopenshell.util.element
import ifcopenshell.util.shape
import pytest

from app.dxf import to_dxf
from app.ifc import schema_errors, to_ifc
from app.model import OperationError, apply

LEVEL = [{"op": "level.create", "id": "L1", "height": 3}]


def wall(i, start, end):
    return {
        "op": "wall.create",
        "id": i,
        "level": "L1",
        "start": start,
        "end": end,
    }


def doc(*ops):
    return apply({"elements": {}}, [*LEVEL, *ops])["elements"]


def offset(i, distance, new_id, **more):
    return {
        "op": "element.offset",
        "id": i,
        "distance": distance,
        "new_id": new_id,
        **more,
    }


def corner(a, b):
    return {"op": "wall.corner", "id": a, "other": b}


def test_offset_goes_left_of_the_drawing_direction():
    e = doc(
        wall("w", [0, 0], [3, 4]),
        {"op": "door.create", "id": "d", "wall": "w", "offset": 1},
        offset("w", 5, "w2"),
        offset("w", -5, "w3"),
    )
    # 3-4-5 wall: the left normal is (-0.8, 0.6), times 5 m is (-4, 3)
    assert e["w2"]["start"] == [-4, 3] and e["w2"]["end"] == [-1, 7]
    assert e["w3"]["start"] == [4, -3] and e["w"]["start"] == [0, 0]
    assert not [v for v in e.values() if v.get("wall") == "w2"]


def test_offset_axes_take_the_next_free_name():
    e = doc(
        {"op": "grid.create", "id": "a", "name": "A", "start": [0, 0], "end": [8, 0]},
        {"op": "grid.create", "id": "n", "name": "1", "start": [0, 0], "end": [0, 6]},
        offset("a", 6, "b"),
        offset("a", 12, "c"),
        offset("n", -3, "n2"),
        offset("n", -6, "n3", name="7"),
    )
    assert (e["b"]["name"], e["c"]["name"], e["n2"]["name"], e["n3"]["name"]) == (
        "B",
        "C",
        "2",
        "7",
    )
    assert e["b"]["start"] == [0, 6] and e["n2"]["start"] == [3, 0]


@pytest.mark.parametrize(
    "op",
    [
        offset("w", 0, "x"),
        offset("w", 1, "w"),
        offset("L1", 1, "x"),
        offset("w", 299, "x"),
        corner("w", "p"),  # parallel
        corner("w", "w"),
        corner("w", "L1"),
    ],
)
def test_offset_and_corner_refusals(op):
    with pytest.raises(OperationError):
        doc(wall("w", [0, 2], [4, 2]), wall("p", [0, 3], [4, 3]), op)


def test_corner_extends_both_walls_and_keeps_doors_in_place():
    e = doc(
        wall("a", [0, 0], [3, 0]),
        wall("b", [4, 1], [4, 5]),
        {"op": "door.create", "id": "d", "wall": "b", "offset": 0.5},
        corner("a", "b"),
    )
    assert e["a"]["end"] == [4, 0] and e["a"]["start"] == [0, 0]
    assert e["b"]["start"] == [4, 0] and e["b"]["end"] == [4, 5]
    assert e["d"]["offset"] == 1.5  # still at y = 1.5


def test_corner_trims_the_short_tails_and_refuses_to_cut_a_door():
    walls = [wall("a", [0, 0], [5, 0]), wall("b", [4, -1], [4, 5])]
    door = {"op": "door.create", "id": "d", "wall": "b", "offset": 2}
    e = doc(*walls, door, corner("a", "b"))
    assert e["a"]["end"] == [4, 0] and e["b"]["start"] == [4, 0]
    assert e["d"]["offset"] == 1
    with pytest.raises(OperationError, match="fall off"):
        doc(*walls, door | {"offset": 0}, corner("a", "b"))


SLAB = {
    "op": "slab.create",
    "id": "s",
    "level": "L1",
    "points": [[0, 0], [6, 0], [6, 5], [0, 5]],
}
HOLE = {
    "op": "opening.create",
    "id": "h",
    "slab": "s",
    "points": [[1, 1], [4, 1], [4, 2.2], [1, 2.2]],
}


@pytest.mark.parametrize(
    "op",
    [
        HOLE | {"id": "x", "slab": "none"},
        HOLE | {"id": "x", "points": [[5, 1], [7, 1], [7, 2]]},  # off the slab
        HOLE | {"id": "x", "points": [[3, 1], [5, 1], [5, 2]]},  # overlaps
        {"op": "element.delete", "id": "s"},
    ],
)
def test_opening_refusals(op):
    with pytest.raises(OperationError):
        doc(SLAB, HOLE, op)


def test_openings_travel_with_their_slab():
    moved = doc(SLAB, HOLE, {"op": "element.move", "id": "s", "dx": 10, "dy": 0})
    assert moved["h"]["points"][0] == [11, 1]
    turned = doc(
        SLAB,
        HOLE,
        {"op": "element.rotate", "id": "s", "centre": [0, 0], "angle": 90},
    )
    assert turned["h"]["points"][0] == [-1, 1]
    both = doc(
        SLAB,
        HOLE,
        {
            "op": "element.mirror",
            "id": "s",
            "axis": [[0, 0], [0, 1]],
            "new_id": "s2",
        },
    )
    (copy,) = [v for v in both.values() if v.get("slab") == "s2"]
    assert copy["points"][0] == [-1, 1] and both["h"]["points"][0] == [1, 1]


def test_opening_voids_the_slab_in_ifc_and_shows_in_dxf():
    model = {"elements": doc(SLAB, HOLE)}
    building = to_ifc("p", "P", model)
    ifc = building.model
    assert schema_errors(building) == []
    (rel,) = ifc.by_type("IfcRelVoidsElement")
    slab, hole = rel.RelatingBuildingElement, rel.RelatedOpeningElement
    assert slab.is_a("IfcSlab") and hole.is_a("IfcOpeningElement")
    assert hole.Name == "h" and hole.PredefinedType == "OPENING"
    # 6 x 5 slab less 3 x 1.2 opening, 0.25 m thick
    quantities = ifcopenshell.util.element.get_pset(slab, "Qto_SlabBaseQuantities")
    assert quantities["NetArea"] == pytest.approx(26.4)
    assert quantities["NetVolume"] == pytest.approx(6.6)
    shape = ifcopenshell.geom.create_shape(ifcopenshell.geom.settings(), slab)
    assert ifcopenshell.util.shape.get_volume(shape.geometry) == pytest.approx(6.6)
    drawing = ezdxf.read(io.StringIO(to_dxf(model).decode()))
    assert len(drawing.modelspace().query('*[layer=="A-FLOR-OPNG"]')) == 3
    assert not drawing.audit().errors
