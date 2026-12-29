import io
import multiprocessing

import ezdxf
import ifcopenshell.api
import pytest
from fastapi.testclient import TestClient

from app import model
from app.dxf import to_dxf
from app.ifc import to_ifc
from app.importer import MAX_BYTES, parse, propose_import
from app.main import create_app
from app.store import Refused

OPS = [
    {"op": "level.create", "id": "L1", "height": 3.2},
    {"op": "wall.create", "id": "south", "level": "L1", "start": [0, 0], "end": [6, 0], "external": True},
    {"op": "wall.create", "id": "east", "level": "L1", "start": [6, 0], "end": [6, 4], "thickness": 0.3},
    {"op": "wall.create", "id": "slant", "level": "L1", "start": [6, 4], "end": [1, 6]},
    {"op": "door.create", "id": "d1", "wall": "south", "offset": 1.0},
    {"op": "window.create", "id": "w1", "wall": "south", "offset": 3.0},
    {"op": "window.create", "id": "w2", "wall": "east", "offset": 0.1},
    {"op": "door.create", "id": "d2", "wall": "slant", "offset": 0.0},
    {"op": "slab.create", "id": "floor", "level": "L1", "points": [[0, 0], [6, 0], [6, 4], [0, 4]]},
    {"op": "space.create", "id": "room", "level": "L1", "name": "Office", "points": [[0, 0], [6, 0], [6, 4]]},
    {"op": "column.create", "id": "c1", "level": "L1", "at": [2, 2], "width": 0.5, "depth": 0.3},
    {"op": "grid.create", "id": "gA", "name": "A", "start": [0, -1], "end": [0, 7]},
]  # fmt: skip
DOC = model.apply(model.empty(), OPS)


def geometry(doc):
    """What a drawing can carry, without ids, so two models can be compared."""
    els = doc["elements"]
    out = []
    for el in els.values():
        row = {k: v for k, v in el.items() if k in ("type", "name", "width", "depth")}
        for key in ("start", "end", "at"):
            if key in el:
                row[key] = [round(v, 3) + 0.0 for v in el[key]]
        if "points" in el:
            row["points"] = sorted([round(a, 3), round(b, 3)] for a, b in el["points"])
        if "wall" in el:
            row["host"] = [round(v, 3) + 0.0 for v in els[el["wall"]]["start"]]
            row["offset"] = round(el["offset"], 3)
        if el["type"] == "wall":
            row["thickness"] = round(el["thickness"], 3)
        if el["type"] != "level":
            out.append(repr(sorted(row.items())))
    return sorted(out)


def rebuilt(fmt, data):
    draft = parse(fmt, data, model.empty())
    return model.apply(model.empty(), draft.ops), draft


def test_dxf_export_comes_back_with_walls_and_openings():
    doc, draft = rebuilt("dxf", to_dxf(DOC))
    assert geometry(doc) == geometry(DOC)
    # dimensions, title text, elevations, section and sheet furniture are reported, not dropped silently
    assert draft.skipped["DIMENSION on layer A-DIMS"] == 3
    assert {"DIMENSION on layer A-DIMS", "TEXT"} <= set(draft.skipped)


def test_ifc_export_comes_back_unchanged():
    doc, draft = rebuilt("ifc", to_ifc("p", "House", DOC).to_bytes())
    assert not draft.skipped and not draft.notes
    want = {k: v for k, v in DOC["elements"].items() if k != "gA"}  # no IfcGrid yet
    got = doc["elements"]
    assert got.keys() == want.keys()
    for key, el in want.items():
        for field, value in el.items():
            if isinstance(value, float):
                assert got[key][field] == pytest.approx(value, abs=0.001), (key, field)
    assert geometry(doc) == geometry({"elements": want})


def test_ifc_second_storey_keeps_its_openings_and_reports_the_rest():
    upper = [
        {"op": "level.create", "id": "L2"},
        {"op": "wall.create", "id": "up", "level": "L2", "start": [0, 0], "end": [0, 5], "height": 2.5},
        {"op": "window.create", "id": "w3", "wall": "up", "offset": 2.0, "sill": 0.5},
    ]  # fmt: skip
    building = to_ifc("p", "House", model.apply(DOC, upper))
    building.add(1, [{"type": "stair", "x": 1, "y": 1}])
    doc, draft = rebuilt("ifc", building.to_bytes())
    got = doc["elements"]
    assert got["L1"]["height"] == 3.2
    assert got["L2"]["height"] == 2.5  # the top storey is as high as its tallest wall
    assert got["w3"]["sill"] == 0.5 and got["w3"]["wall"] == "up"
    assert dict(draft.skipped) == {"IfcStair": 1}


def drawing(build, units=ezdxf.units.MM):
    dxf = ezdxf.new("R2018")
    dxf.units = units
    build(dxf.modelspace())
    stream = io.StringIO()
    dxf.write(stream)
    return stream.getvalue().encode()


def test_foreign_dxf_is_scaled_moved_and_counts_what_it_cannot_read():
    def build(msp):
        wall = {"layer": "Стены"}
        msp.add_line((500_000, 0), (505_000, 0), dxfattribs=wall)
        msp.add_line((0, 0), (10, 0), dxfattribs=wall)
        msp.add_circle((0, 0), 1000, dxfattribs={"layer": "FURN"})

    doc, draft = rebuilt("dxf", drawing(build))
    walls = [e for e in doc["elements"].values() if e["type"] == "wall"]
    assert [(w["start"], w["end"]) for w in walls] == [([-2, 0], [3, 0])]
    assert "moved by (-502, 0)" in draft.notes[0]
    assert draft.skipped["CIRCLE on layer FURN"] == 1
    assert draft.skipped["wall line shorter than 0.1 m"] == 1


def test_too_large_or_broken_files_are_refused_without_internals():
    with pytest.raises(Refused, match="larger than"):
        parse("ifc", b"0" * (MAX_BYTES + 1), model.empty())
    for fmt in ("ifc", "dxf"):
        with pytest.raises(Refused, match=f"could not read this as an {fmt.upper()} file$"):  # fmt: skip
            parse(fmt, b"\x00 not a drawing", model.empty())

    def many(msp):
        for i in range(model.MAX_OPERATIONS + 1):
            msp.add_line((0, i), (1000, i), dxfattribs={"layer": "WALL"})

    with pytest.raises(Refused, match="at most 500"):
        parse("dxf", drawing(many), model.empty())


def test_import_only_proposes_and_needs_the_token(store):
    pid = store.create_project("House")
    http = TestClient(create_app(store, "secret"))
    url = f"/api/projects/{pid}/import/dxf"
    assert http.post(url, content=to_dxf(DOC)).status_code == 401
    token = {"x-axiom-token": "secret"}
    made = http.post(url, content=to_dxf(DOC), headers=token)
    assert made.status_code == 200, made.text
    assert made.json()["skipped"]["DIMENSION on layer A-DIMS"] == 3
    project = store.project(pid)
    assert project["head"] == 0 and not project["model"]["elements"]
    assert project["proposals"][0]["state"] == "AWAITING_APPROVAL"
    assert "3 x DIMENSION" in project["proposals"][0]["note"]
    again = http.post(url, content=to_dxf(DOC), headers=token)
    assert again.status_code == 409
    big = http.post(url, content=b"0" * (MAX_BYTES + 1), headers=token)
    assert big.status_code == 413


# ---- security review findings -------------------------------------------------------------------

SLABBED = model.apply(
    model.empty(),
    [
        {"op": "level.create", "id": "L1"},
        {"op": "wall.create", "id": "w", "level": "L1", "start": [0, 0], "end": [6, 0]},
        {"op": "slab.create", "id": "floor", "level": "L1", "points": [[0, 0], [6, 0], [6, 4], [0, 4]]},
        {"op": "opening.create", "id": "shaft", "slab": "floor", "points": [[1, 1], [2, 1], [2, 2], [1, 2]]},
    ],
)  # fmt: skip


def edited(change, doc=SLABBED):
    """Our own export of `doc`, altered the way a foreign tool might have written it."""
    ifc = to_ifc("p", "House", doc).model
    change(ifc)
    return ifc.to_string().encode()


def solid(ifc, name):
    product = next(e for e in ifc.by_type("IfcElement") if e.Name == name)
    body = [r for r in product.Representation.Representations if r.RepresentationIdentifier == "Body"]  # fmt: skip
    return body[0], body[0].Items[0]


def clip(ifc, name, itself=False):
    body, item = solid(ifc, name)
    result = ifc.create_entity("IfcBooleanResult", "DIFFERENCE", item, item)
    if itself:
        result.FirstOperand = result
    body.Items = [result]


def test_self_referencing_boolean_does_not_hang():
    data = edited(lambda ifc: clip(ifc, "w", itself=True))
    process = multiprocessing.get_context("fork").Process(
        target=parse, args=("ifc", data, model.empty())
    )
    process.start()
    process.join(20)
    hung = process.is_alive()
    process.kill()
    assert not hung
    assert parse("ifc", data, model.empty()).skipped["IfcWall: no extruded body"] == 1


def test_slab_openings_come_in_and_booleans_are_counted():
    doc, draft = rebuilt("ifc", edited(lambda ifc: None))
    assert doc["elements"]["shaft"]["slab"] == "floor" and not draft.skipped
    _, draft = rebuilt("ifc", edited(lambda ifc: clip(ifc, "w")))
    assert draft.skipped["IfcWall: clipping or boolean cut not applied"] == 1


def test_profile_voids_are_imported_on_slabs_and_counted_elsewhere():
    def void(ifc):
        def ring(*pts):
            points = [ifc.create_entity("IfcCartesianPoint", [float(v) for v in p]) for p in [*pts, pts[0]]]  # fmt: skip
            return ifc.create_entity("IfcPolyline", points)

        for name, outer, inner in (
            ("floor", ((0, 0), (6, 0), (6, 4), (0, 4)), ((3, 1), (4, 1), (4, 2), (3, 2))),
            ("w", ((0, -0.1), (6, -0.1), (6, 0.1), (0, 0.1)), ((1, -0.05), (2, -0.05), (2, 0.05), (1, 0.05))),
        ):  # fmt: skip
            item = solid(ifc, name)[1]
            item.SweptArea = ifc.create_entity(
                "IfcArbitraryProfileDefWithVoids",
                ProfileType="AREA",
                OuterCurve=ring(*outer),
                InnerCurves=[ring(*inner)],
            )
            item.Position = None

    doc, draft = rebuilt("ifc", edited(void))
    holes = [e for e in doc["elements"].values() if e["type"] == "opening"]
    assert len(holes) == 2  # the shaft and the profile's own void
    assert draft.skipped["IfcWall: hole in its outline"] == 1


def walls_dxf(*lines):
    def build(msp):
        for a, b in lines:
            msp.add_line(a, b, dxfattribs={"layer": "WALL"})

    return drawing(build)


SITE = [((500_000, 0), (506_000, 0)), ((506_000, 0), (506_000, 4_000)), ((500_000, 0), (500_000, 4_000))]  # fmt: skip


def test_one_stray_does_not_reject_or_move_the_building():
    doc, draft = rebuilt("dxf", walls_dxf(*SITE, ((-9e8, 0), (-9e8, 5_000))))
    walls = [e for e in doc["elements"].values() if e["type"] == "wall"]
    assert len(walls) == 3 and all(abs(v) <= 3 for w in walls for v in w["start"])
    assert any("wall.create refused" in reason for reason in draft.skipped)
    near = [((0, 0), (6_000, 0)), ((6_000, 0), (6_000, 4_000))]
    _, draft = rebuilt("dxf", walls_dxf(*near, ((9e8, 0), (9e8, 5_000))))
    assert not any("moved" in note for note in draft.notes)


def test_site_coordinates_are_not_recentred_into_a_model_with_elements():
    with pytest.raises(Refused, match="already has elements"):
        parse("dxf", walls_dxf(*SITE), SLABBED)


def test_move_note_comes_first_and_is_not_cut_off(store):
    def build(msp):
        for a, b in SITE:
            msp.add_line(a, b, dxfattribs={"layer": "WALL"})
        for i in range(40):
            msp.add_circle((0, 0), 1, dxfattribs={"layer": f"a-rather-long-layer-name-{i}"})  # fmt: skip

    pid = store.create_project("House")
    propose_import(store, pid, "dxf", drawing(build), "me")
    note = store.project(pid)["proposals"][0]["note"]
    assert note.startswith("Imported from DXF. Note: moved by")
    assert len(note) < 600 and note.endswith("others.")


def test_quadratic_work_is_refused_early():
    many = 2 * model.MAX_OPERATIONS + 1

    def texts(msp):
        for i in range(many):
            msp.add_text("A", dxfattribs={"layer": "GRID", "insert": (i, 0)})

    def axes(msp):
        for i in range(many):
            msp.add_line((0, i), (10, i), dxfattribs={"layer": "GRID"})

    def boxes(msp):
        for i in range(many):
            y = i * 1000
            msp.add_lwpolyline([(0, y), (900, y), (900, y + 200), (0, y + 200)], close=True, dxfattribs={"layer": "WALL"})  # fmt: skip

    for build in (texts, axes, boxes):
        with pytest.raises(Refused, match="too many"):
            parse("dxf", drawing(build), model.empty())

    def columns(ifc):
        for _ in range(10 * model.MAX_OPERATIONS + 1):
            ifcopenshell.api.run("root.create_entity", ifc, ifc_class="IfcColumn")

    with pytest.raises(Refused, match="too many"):
        parse("ifc", edited(columns), model.empty())


def test_height_notes_collapse_and_dropped_offsets_are_mentioned():
    doc = model.apply(
        SLABBED,
        [{"op": "space.create", "id": "room", "level": "L1", "name": "r", "points": [[0, 0], [6, 0], [6, 4]]}],
    )  # fmt: skip

    def raise_up(ifc):
        for product in ifc.by_type("IfcWall") + ifc.by_type("IfcSlab") + ifc.by_type("IfcSpace"):  # fmt: skip
            point = product.ObjectPlacement.RelativePlacement.Location
            x, y, z = point.Coordinates
            point.Coordinates = (x, y, z + 0.5)

    _, draft = rebuilt("ifc", edited(raise_up, doc))
    note = next(n for n in draft.notes if "height above the level" in n)
    assert all(part in note for part in ("wall", "slab", "space"))

    low = to_ifc("p", "House", model.apply(model.empty(), [{"op": "level.create", "id": f"L{i}"} for i in range(4)]))  # fmt: skip
    for i, storey in enumerate(low.model.by_type("IfcBuildingStorey")):
        storey.Elevation = i * 0.5
    notes = parse("ifc", low.model.to_string().encode(), model.empty()).notes
    assert len([n for n in notes if "storey height" in n]) == 1
