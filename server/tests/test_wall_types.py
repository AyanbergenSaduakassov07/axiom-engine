import ifcopenshell.util.element
import pytest

from app import model
from app.ifc import schema_errors, to_ifc
from app.quantities import quantities

OPS = [
    {"op": "level.create", "id": "L1", "height": 3},
    {"op": "wall.create", "id": "a", "level": "L1", "start": [0, 0], "end": [5, 0],
     "external": True, "wall_type": "brick_insulated"},
    {"op": "wall.create", "id": "b", "level": "L1", "start": [0, 0], "end": [0, 4]},
    {"op": "wall.type", "id": "b", "wall_type": "partition"},
    {"op": "window.create", "id": "w", "wall": "a", "offset": 2},
    {"op": "door.create", "id": "d", "wall": "b", "offset": 0.5},
]  # fmt: skip


def build():
    return model.apply(model.empty(), OPS)


def test_thickness_follows_the_layers():
    elements = build()["elements"]
    assert elements["a"]["thickness"] == 0.5  # 20 render + 100 wool + 380 brick
    assert elements["b"]["thickness"] == 0.1  # 12.5 + 75 + 12.5


@pytest.mark.parametrize(
    "op",
    [
        {"op": "element.set", "id": "a", "thickness": 0.3},
        {"op": "wall.create", "id": "x", "level": "L1", "start": [0, 1], "end": [2, 1],
         "thickness": 0.3, "wall_type": "partition"},
        {"op": "wall.type", "id": "w", "wall_type": "partition"},
        {"op": "wall.type", "id": "a", "wall_type": "straw"},
    ],
)  # fmt: skip
def test_refused(op):
    with pytest.raises(model.OperationError):
        model.apply(build(), [op])


def test_clearing_the_type_keeps_the_thickness_and_frees_it():
    doc = model.apply(build(), [{"op": "wall.type", "id": "a", "wall_type": None}])
    assert "wall_type" not in doc["elements"]["a"]
    assert doc["elements"]["a"]["thickness"] == 0.5
    model.apply(doc, [{"op": "element.set", "id": "a", "thickness": 0.3}])


def test_material_volumes():
    rows, _ = quantities(build())
    found = {r["item"]: r["volume_m3"] for r in rows if r["section"] == "material"}
    # net areas: a = 15 - 2.25 = 12.75 m2; b = 12 - 1.89 = 10.11 m2
    assert found == {
        "Cement render": pytest.approx(0.255),  # 12.75 x 0.020
        "Mineral wool": pytest.approx(2.033, abs=1e-3),  # 12.75 x 0.1 + 10.11 x 0.075
        "Ceramic brick": pytest.approx(4.845),  # 12.75 x 0.38
        "Gypsum board": pytest.approx(0.253, abs=1e-3),  # 10.11 x 0.025
    }
    assert any("brick" in r["item"].lower() for r in rows if r["section"] == "wall")


def test_ifc_has_layer_sets():
    building = to_ifc("p", "P", build())
    assert schema_errors(building) == []
    walls = {w.Name: w for w in building.model.by_type("IfcWall")}
    usage = ifcopenshell.util.element.get_material(walls["a"])
    assert usage.is_a("IfcMaterialLayerSetUsage")
    assert usage.OffsetFromReferenceLine == pytest.approx(-0.25)
    layers = usage.ForLayerSet.MaterialLayers
    assert [(x.Material.Name, x.LayerThickness) for x in layers] == [
        ("Cement render", 0.02),
        ("Mineral wool", 0.1),
        ("Ceramic brick", 0.38),
    ]
