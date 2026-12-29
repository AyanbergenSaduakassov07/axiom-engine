"""2D CAD drawing (DXF, opened by AutoCAD and other CAD tools) from the same document as the IFC."""

import io
import math
from typing import Any

import ezdxf
from ezdxf.enums import TextEntityAlignment

# layer name -> AutoCAD colour index
LAYERS = {
    "A-WALL": 7, "A-DOOR": 30, "A-GLAZ": 5, "A-FLOR": 8, "A-ROOF": 9, "A-AREA": 3, "A-DIMS": 2, "S-COLS": 1, "A-GRID": 4,
}  # fmt: skip


def to_dxf(doc: dict[str, Any]) -> bytes:
    drawing = ezdxf.new("R2018", setup=True)
    drawing.units = ezdxf.units.M
    for name, colour in LAYERS.items():
        drawing.layers.add(name, color=colour)
    msp = drawing.modelspace()
    elements = doc["elements"]
    levels = [k for k, e in elements.items() if e["type"] == "level"]
    shift: float | None = None
    for level in levels:  # levels are drawn side by side, each with its own title
        points = [
            p
            for e in elements.values()
            if e.get("level") == level or e["type"] == "grid"
            for p in e.get("points")
            or ([e["at"]] if "at" in e else [e["start"], e["end"]])
        ]
        left = min((p[0] for p in points), default=0.0)
        width = max((p[0] for p in points), default=0.0) - left
        # the first level keeps its own coordinates; later ones start clear of the one before
        dx = shift - left if shift is not None else 0.0
        _draw_level(msp, elements, level, dx, left)
        shift = dx + left + width + 5.0
    stream = io.StringIO()
    drawing.write(stream)
    return stream.getvalue().encode()


def _draw_level(msp: Any, elements: dict, level: str, dx: float, left: float) -> None:
    on_level = {k: e for k, e in elements.items() if e.get("level") == level}
    for axis in (e for e in elements.values() if e["type"] == "grid"):
        _draw_axis(msp, axis, dx)
    for key, element in on_level.items():
        kind = element["type"]
        if kind == "column":
            (x, y), w, d = (
                element["at"],
                element.get("width", 0.4) / 2,
                element.get("depth", 0.4) / 2,
            )
            corners = [
                (x - w + dx, y - d),
                (x + w + dx, y - d),
                (x + w + dx, y + d),
                (x - w + dx, y + d),
            ]
            msp.add_lwpolyline(corners, close=True, dxfattribs={"layer": "S-COLS"})
        if kind == "wall":
            hosted = [e for e in elements.values() if e.get("wall") == key]
            _draw_wall(msp, element, hosted, dx)
        elif kind in ("slab", "roof", "space"):
            layer = {"slab": "A-FLOR", "roof": "A-ROOF", "space": "A-AREA"}[kind]
            points = [(x + dx, y) for x, y in element["points"]]
            msp.add_lwpolyline(points, close=True, dxfattribs={"layer": layer})
            if kind == "space":
                centre = (
                    sum(p[0] for p in points) / len(points),
                    sum(p[1] for p in points) / len(points),
                )
                label = msp.add_text(element.get("name") or key, height=0.2)
                label.set_placement(centre, align=TextEntityAlignment.MIDDLE_CENTER)
                label.dxf.layer = "A-AREA"
    title = msp.add_text(elements[level].get("name") or level, height=0.35)
    title.set_placement((dx + left, -2.0))


def _draw_axis(msp: Any, axis: dict, dx: float) -> None:
    (ax, ay), (bx, by) = axis["start"], axis["end"]
    length = math.dist((ax, ay), (bx, by))
    ux, uy = (bx - ax) / length, (by - ay) / length
    msp.add_line(
        (ax + dx, ay),
        (bx + dx, by),
        dxfattribs={"layer": "A-GRID", "linetype": "CENTER"},
    )
    bubble = (ax - ux * 0.4 + dx, ay - uy * 0.4)
    msp.add_circle(bubble, 0.4, dxfattribs={"layer": "A-GRID"})
    label = msp.add_text(axis["name"], height=0.35)
    label.set_placement(bubble, align=TextEntityAlignment.MIDDLE_CENTER)
    label.dxf.layer = "A-GRID"


def _draw_wall(msp: Any, wall: dict, openings: list[dict], dx: float) -> None:
    (ax, ay), (bx, by) = wall["start"], wall["end"]
    length = math.dist((ax, ay), (bx, by))
    ux, uy = (bx - ax) / length, (by - ay) / length
    half = wall.get("thickness", 0.2) / 2

    def at(along: float, side: float) -> tuple[float, float]:
        return (ax + ux * along - uy * side + dx, ay + uy * along + ux * side)

    solid = 0.0
    for opening in sorted(openings, key=lambda o: o["offset"]):
        start, end = opening["offset"], opening["offset"] + opening["width"]
        _box(msp, at, solid, start, half, "A-WALL")
        if opening["type"] == "window":
            _box(msp, at, start, end, half, "A-GLAZ")
            msp.add_line(at(start, 0), at(end, 0), dxfattribs={"layer": "A-GLAZ"})
        else:
            hinge = at(start, half)
            msp.add_line(
                hinge, at(start, half + end - start), dxfattribs={"layer": "A-DOOR"}
            )
            angle = math.degrees(math.atan2(uy, ux))
            msp.add_arc(
                hinge, end - start, angle, angle + 90, dxfattribs={"layer": "A-DOOR"}
            )
        solid = end
    _box(msp, at, solid, length, half, "A-WALL")
    msp.add_aligned_dim(
        p1=at(0, 0),
        p2=at(length, 0),
        distance=0.6,
        dxfattribs={"layer": "A-DIMS"},
        # the drawing is in metres; dimensions read in millimetres
        override={"dimlfac": 1000, "dimdec": 0},
    ).render()


def _box(msp: Any, at: Any, start: float, end: float, half: float, layer: str) -> None:
    if end - start > 1e-6:
        corners = [at(start, half), at(end, half), at(end, -half), at(start, -half)]
        msp.add_lwpolyline(corners, close=True, dxfattribs={"layer": layer})
