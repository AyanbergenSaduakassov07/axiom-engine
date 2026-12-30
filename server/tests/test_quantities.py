import csv
import io

from fastapi.testclient import TestClient

from app import model
from app.main import create_app
from app.quantities import quantities, to_csv


def _wall(eid, end, **extra):
    base = {"op": "wall.create", "id": eid, "level": "L1", "start": [0, 0]}
    return base | {"end": end} | extra


OPS = [
    {"op": "level.create", "id": "L1", "height": 3},
    _wall("a", [5, 0]),
    _wall("b", [0, 4]),
    _wall("c", [-4, 0], thickness=0.4, height=2.5, external=True),
    {"op": "door.create", "id": "d1", "wall": "a", "offset": 0.5},
    {"op": "door.create", "id": "d2", "wall": "b", "offset": 0.5},
    {"op": "window.create", "id": "w1", "wall": "a", "offset": 2},
    {"op": "slab.create", "id": "s", "level": "L1", "points": [[0, 0], [5, 0], [5, 4], [0, 4]]},
    {"op": "roof.create", "id": "r", "level": "L1", "thickness": 0.3,
     "points": [[0, 0], [5, 0], [5, 4], [0, 4]]},
    {"op": "space.create", "id": "room", "level": "L1", "name": "Kitchen",
     "points": [[0.1, 0.1], [4.9, 0.1], [4.9, 3.9], [0.1, 3.9]]},
    {"op": "column.create", "id": "k1", "level": "L1", "at": [0, 0]},
    {"op": "column.create", "id": "k2", "level": "L1", "at": [5, 0]},
    {"op": "grid.create", "id": "g", "name": "A", "start": [0, 0], "end": [5, 0]},
]  # fmt: skip


def _rows(doc):
    rows, ignored = quantities(doc)
    return {(r["section"], r.get("item")): r for r in rows}, ignored


def test_hand_computed_quantities():
    rows, ignored = _rows(model.apply(model.empty(), OPS))
    assert ignored == []
    # walls a+b: 9 m x 3 m = 27 m2; openings 2 x 0.9x2.1 + 1.5x1.5 = 6.03
    inner = rows["wall", "internal 200 mm"]
    assert (inner["length_m"], inner["area_gross_m2"]) == (9, 27)
    assert (inner["openings_m2"], inner["area_net_m2"]) == (6.03, 20.97)
    assert inner["volume_m3"] == 4.194
    outer = rows["wall", "external 400 mm"]  # 4 m x 2.5 m x 0.4 m
    assert (outer["area_net_m2"], outer["volume_m3"]) == (10, 4)
    door = rows["door", "900 x 2100 mm"]
    assert (door["count"], door["openings_m2"]) == (2, 3.78)
    window = rows["window", "1500 x 1500 mm, sill 900 mm"]
    assert (window["count"], window["openings_m2"]) == (1, 2.25)
    assert (rows["slab", "s"]["area_net_m2"], rows["slab", "s"]["volume_m3"]) == (20, 5)
    assert rows["roof", "r"]["volume_m3"] == 6
    assert rows["room", "Kitchen"]["area_net_m2"] == 18.24
    column = rows["column", "400 x 400 x 3000 mm"]
    assert (column["count"], column["volume_m3"]) == (2, 0.96)


def test_beams_stairs_and_slab_openings_are_counted():
    extra = [
        {"op": "level.create", "id": "L2"},
        {"op": "beam.create", "id": "bm", "level": "L1", "start": [0, 0], "end": [4, 0]},
        {"op": "stair.create", "id": "st", "level": "L1", "start": [0, 1], "end": [4.5, 1]},
        {"op": "opening.create", "id": "o", "slab": "s",
         "points": [[1, 1], [3, 1], [3, 2], [1, 2]]},
    ]  # fmt: skip
    rows, ignored = _rows(model.apply(model.empty(), OPS + extra))
    assert ignored == []
    beam = rows["beam", "300 x 500 mm"]
    assert (beam["count"], beam["length_m"], beam["volume_m3"]) == (1, 4, 0.6)
    stair = rows["stair", "width 1200 mm"]
    assert (stair["count"], stair["length_m"]) == (1, 4.5)
    slab = rows["slab", "s"]
    assert (slab["area_gross_m2"], slab["openings_m2"]) == (20, 2)
    assert (slab["area_net_m2"], slab["volume_m3"]) == (18, 4.5)


def test_unknown_types_are_listed_not_counted():
    doc = model.apply(model.empty(), OPS[:2])
    doc["elements"]["x"] = {"type": "ramp", "level": "L1"}
    rows, ignored = _rows(doc)
    assert ignored == ["ramp: x"]
    assert {section for section, _ in rows} == {"wall"}
    assert "ramp: x" in to_csv("p", 1, doc).decode("utf-8-sig")


def test_names_cannot_become_formulas():
    doc = model.apply(model.empty(), OPS)
    doc["elements"]["room"]["name"] = "=HYPERLINK(1)"
    doc["elements"]["L1"]["name"] = " @SUM(1)"
    doc["elements"]["s"]["name"] = "x;=1+1\n+2"
    text = to_csv("-2+3", 1, doc).decode("utf-8-sig")
    cells = [c for row in csv.reader(io.StringIO(text)) for c in row]
    assert {"'=HYPERLINK(1)", "'@SUM(1)", "x,=1+1 +2"} <= set(cells)
    assert not [c for c in cells if c.startswith(("=", "+", "-", "@"))]
    assert not [c for c in cells if ";" in c]


def test_download_needs_the_token_and_states_the_rules(store):
    pid = store.create_project("Дом")
    p = store.propose(pid, 0, OPS, "human", "n")
    store.approve(p["id"], p["digest"], "human")
    http = TestClient(create_app(store, "secret"))
    url = f"/api/projects/{pid}/csv"
    assert http.get(url).status_code == 401
    response = http.get(url, headers={"x-axiom-token": "secret"})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    text = response.content.decode("utf-8-sig")
    for part in (
        "Дом",
        "from the project model",
        "net = gross minus",
        "Not checked against",
        "volume_m3",
    ):
        assert part in text
