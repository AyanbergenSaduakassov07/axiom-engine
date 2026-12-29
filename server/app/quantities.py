"""Quantities schedule (ведомость объёмов) taken from the model document, as CSV."""

import csv
import io
import math
from typing import Any

import shapely

from app.wall_types import WALL_TYPES

COLUMNS = (
    "section", "level", "item", "count", "length_m", "area_gross_m2", "openings_m2",
    "area_net_m2", "volume_m3",
)  # fmt: skip
NOTES = (
    "Values are computed from the project model, not measured on site.",
    "Units: m, m2, m3, pieces; sizes in item names are in mm.",
    (
        "Walls: gross area = axis length x height, net = gross minus door and window openings,"
        " volume = net area x thickness. Overlaps at joints and with columns or slabs are not deducted."
    ),
    (
        "Materials: typed walls only, net wall area x layer thickness. Wall types are illustrative,"
        " not checked against KZ norms; no thermal performance is claimed."
    ),
    (
        "Slabs, roofs, rooms: plan area of the outline (roof slope is not modelled);"
        " slab and roof openings are deducted."
    ),
    "Beams: volume = width x depth x axis length. Stairs: plan run only, no volume.",
    "Not checked against a KZ estimating norm.",
)
SECTIONS = ("wall", "door", "window", "slab", "roof", "room", "column", "beam", "stair", "material")
# grid axes and levels carry no quantity
KNOWN = {"level", "grid", "wall", "door", "window", "slab", "roof", "space", "column", "beam", "stair", "opening"}


def quantities(doc: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
    """Rows of the schedule, level by level, and the elements of unknown type left out."""
    elements = doc["elements"]
    rows: list[dict[str, Any]] = []
    for level_id, level in elements.items():
        if level["type"] == "level":
            found = _level(elements, level_id, level)
            rows += sorted(found, key=lambda r: SECTIONS.index(r["section"]))
    ignored = [
        f"{e['type']}: {k}" for k, e in elements.items() if e["type"] not in KNOWN
    ]
    rounded = [
        {k: round(v, 3) if isinstance(v, float) else v for k, v in r.items()}
        for r in rows
    ]
    return rounded, ignored


def _level(elements: dict, level_id: str, level: dict) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str], dict[str, Any]] = {}

    def add(section: str, item: str, **values: float) -> None:
        row = groups.setdefault(
            (section, item),
            {
                "section": section,
                "level": level.get("name") or level_id,
                "item": item,
                "count": 0,
            },
        )
        row["count"] += 1
        for key, value in values.items():
            row[key] = row.get(key, 0.0) + value

    single: list[dict[str, Any]] = []
    for eid, el in elements.items():
        if el.get("level") != level_id:
            continue
        kind = el["type"]
        if kind == "wall":
            openings = [o for o in elements.values() if o.get("wall") == eid]
            openings = [o for o in openings if o["type"] in ("door", "window")]
            _wall(add, el, el.get("height", level["height"]), openings)
        elif kind == "column":
            w, d = el["width"], el["depth"]
            h = el.get("height", level["height"])
            add("column", f"{_mm(w)} x {_mm(d)} x {_mm(h)} mm", volume_m3=w * d * h)
        elif kind == "beam":
            w, d = el["width"], el["depth"]
            length = math.dist(el["start"], el["end"])
            item = f"{_mm(w)} x {_mm(d)} mm"
            add("beam", item, length_m=length, volume_m3=w * d * length)
        elif kind == "stair":
            run = math.dist(el["start"], el["end"])
            add("stair", f"width {_mm(el['width'])} mm", length_m=run)
        elif kind in ("slab", "roof", "space"):
            area = shapely.Polygon(el["points"]).area
            row = {
                "section": "room" if kind == "space" else kind,
                "level": level.get("name") or level_id,
                "item": el.get("name") or eid,
                "count": 1,
                "area_net_m2": area,
            }
            if kind != "space":
                holes = sum(
                    shapely.Polygon(o["points"]).area
                    for o in elements.values()
                    if o.get("slab") == eid
                )
                if holes:
                    row |= {"area_gross_m2": area, "openings_m2": holes}
                    row["area_net_m2"] = area - holes
                row["volume_m3"] = (area - holes) * el["thickness"]
            single.append(row)
    return [*groups.values(), *single]


def _wall(add: Any, wall: dict, height: float, openings: list[dict]) -> None:
    length = math.dist(wall["start"], wall["end"])
    gross = length * height
    holes = sum(o["width"] * o["height"] for o in openings)
    side = "external" if wall.get("external") else "internal"
    item = f"{side} {_mm(wall['thickness'])} mm"
    if "wall_type" in wall:
        name, layers = WALL_TYPES[wall["wall_type"]]
        item += f", {name}"
        volumes: dict[str, float] = {}
        for material, thickness in layers:
            volumes[material] = volumes.get(material, 0) + (gross - holes) * thickness
        for material, volume in volumes.items():  # count = walls that contain it
            add("material", material, volume_m3=volume)
    add(
        "wall",
        item,
        length_m=length,
        area_gross_m2=gross,
        openings_m2=holes,
        area_net_m2=gross - holes,
        volume_m3=(gross - holes) * wall["thickness"],
    )
    for o in openings:
        item = f"{_mm(o['width'])} x {_mm(o['height'])} mm"
        if o["type"] == "window":
            item += f", sill {_mm(o.get('sill', 0))} mm"
        if o.get("fire_rating"):
            item += f", fire rating {o['fire_rating']}"
        add(o["type"], item, openings_m2=o["width"] * o["height"])


def _mm(metres: float) -> int:
    return round(metres * 1000)


def _cell(value: Any) -> Any:
    """Spreadsheets run text that starts like a formula; ';' is a delimiter in ru/kk Excel."""
    if not isinstance(value, str):
        return value
    text = " ".join(value.split()).replace(";", ",")
    formula = text.startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠"))
    return f"'{text}" if formula else text


def to_csv(name: str, revision: int, doc: dict[str, Any]) -> bytes:
    rows, ignored = quantities(doc)
    stream = io.StringIO()
    writer = csv.writer(stream)
    title = f"# Quantities schedule (ведомость объёмов): {name}, revision {revision}"
    left_out = ", ".join(ignored) or "none"
    for line in (
        title,
        *(f"# {n}" for n in NOTES),
        f"# Left out (unknown type): {left_out}",
    ):
        writer.writerow([_cell(line)])
    writer.writerow(COLUMNS)
    for row in rows:
        writer.writerow([_cell(row.get(column, "")) for column in COLUMNS])
    return stream.getvalue().encode("utf-8-sig")  # the BOM makes Excel read Cyrillic
