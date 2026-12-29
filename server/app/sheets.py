"""Elevations, one building section, level marks and sheet frames for the DXF export.

Every element is a prism (plan outline, bottom, top). A view looks horizontally: `right` is the
plan direction that runs to the right on paper, and the viewer looks to its left-hand normal.

The frame and title block follow the common GOST 21.101 layout (20 mm binding margin, 5 mm
elsewhere, 185 x 55 mm block bottom right). They have NOT been verified against the standard.
"""

import itertools
import math
from typing import Any

import shapely
from ezdxf import bbox
from ezdxf.enums import TextEntityAlignment

from app.model import MAX_COORD, stair_steps

SIDES = {
    "south": (1, 0),
    "north": (-1, 0),
    "east": (0, 1),
    "west": (0, -1),
}  # +y is north
TITLES = {"south": "Южный фасад", "north": "Северный фасад", "east": "Восточный фасад", "west": "Западный фасад"}  # fmt: skip
LAYERS = {"A-ELEV": 7, "A-ELEV-OPNG": 5, "A-SECT": 1, "A-VIEW-DIMS": 2, "A-LEVL": 4, "A-SHEET": 7, "A-SHEET-FRAME": 7}  # fmt: skip
FORMATS = ((420, 297), (594, 420), (841, 594), (1189, 841))  # A3..A0 landscape, mm
FAR = 1e4
Cut = tuple[tuple[float, float], tuple[float, float]]


def parse_cut(text: str) -> Cut:
    """'x1,y1,x2,y2' in metres."""
    values = [float(v) for v in text.split(",")]
    if len(values) != 4 or not all(abs(v) <= MAX_COORD for v in values):
        raise ValueError(f"cut: give x1,y1,x2,y2 within {MAX_COORD} m")
    p, q = (values[0], values[1]), (values[2], values[3])
    if math.dist(p, q) < 0.1:
        raise ValueError("cut: the two points are the same")
    return p, q


def default_cut(elements: dict) -> Cut | None:
    """Across the middle of the longer plan side."""
    points = [
        p
        for e in elements.values()
        if e["type"] != "grid"
        for p in [
            *e.get("points", []),
            *(e[k] for k in ("start", "end", "at") if k in e),
        ]
    ]
    if not points:
        return None
    xs, ys = zip(*points)
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    if x1 - x0 >= y1 - y0:
        return ((x0 + x1) / 2, y0), ((x0 + x1) / 2, max(y1, y0 + 1))
    return (x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2)


def section_frame(cut: Cut) -> tuple[tuple[float, float], float]:
    """(right, depth of the cut plane) for a section looking left of the line p -> q."""
    (px, py), (qx, qy) = cut
    length = math.dist(*cut)
    rx, ry = (qx - px) / length, (qy - py) / length
    return (rx, ry), py * rx - px * ry


def _levels(elements: dict) -> dict[str, tuple[float, float]]:
    """level id -> (elevation, height); creation order stacks them, as in ifc.py."""
    result, elevation = {}, 0.0
    for key, el in elements.items():
        if el["type"] == "level":
            height = el.get("height", 3.0)
            result[key] = (elevation, height)
            elevation += height
    return result


def _strip(start, end, a: float, b: float, side: float) -> shapely.Polygon:
    """The plan rectangle from `a` to `b` metres along start -> end, `side` each way."""
    length = math.dist(start, end)
    ux, uy = (end[0] - start[0]) / length, (end[1] - start[1]) / length
    return shapely.Polygon(
        [
            (start[0] + ux * along - uy * across, start[1] + uy * along + ux * across)
            for along, across in ((a, side), (b, side), (b, -side), (a, -side))
        ]
    )


def _prisms(el: dict, elevation: float, height: float, holes: list) -> list[tuple]:
    """(plan outline, z bottom, z top) pieces of one element."""
    kind, z = el["type"], elevation
    if kind == "wall":
        length = math.dist(el["start"], el["end"])
        outline = _strip(
            el["start"], el["end"], 0, length, el.get("thickness", 0.2) / 2
        )
        return [(outline, z, z + el.get("height", height))]
    if kind in ("slab", "roof"):
        outline = shapely.Polygon(el["points"])
        for hole in holes:
            outline = outline.difference(shapely.Polygon(hole["points"]))
        top = z + (height if kind == "roof" else 0)
        return [(outline, top - el.get("thickness", 0.25), top)]
    if kind == "column":
        (x, y), w, d = el["at"], el.get("width", 0.4) / 2, el.get("depth", 0.4) / 2
        c, s = (
            math.cos(math.radians(el.get("angle", 0))),
            math.sin(math.radians(el.get("angle", 0))),
        )
        outline = shapely.Polygon(
            [(x + i * c - j * s, y + i * s + j * c) for i, j in ((-w, -d), (w, -d), (w, d), (-w, d))]
        )  # fmt: skip
        return [(outline, z, z + el.get("height", height))]
    if kind == "beam":
        length = math.dist(el["start"], el["end"])
        outline = _strip(el["start"], el["end"], 0, length, el.get("width", 0.3) / 2)
        return [(outline, z + height - el.get("depth", 0.5), z + height)]
    if kind == "stair":
        length = math.dist(el["start"], el["end"])
        risers, going = stair_steps(height, length)
        rise = height / risers
        half = el.get("width", 1.2) / 2
        # each step is a block with the 0.2 m waist the IFC stair has
        return [
            (
                _strip(el["start"], el["end"], i * going, (i + 1) * going, half),
                z + max(0.0, i * rise - 0.2),
                z + (i + 1) * rise,
            )
            for i in range(risers)
        ]
    return []


def project(
    doc: dict[str, Any], right: tuple[float, float], at: float | None = None
) -> tuple[list[tuple[str, list]], list[shapely.Polygon]]:
    """Visible lines (layer, [(u, z)]) and cut shapes of a view; `at` makes it a section."""
    elements = doc["elements"]
    levels = _levels(elements)
    rx, ry = right
    near = -FAR if at is None else at
    front = shapely.box(-FAR, near, FAR, FAR)
    plane = shapely.LineString([(-FAR, near), (FAR, near)])
    items: list[tuple[float, str, Any]] = []  # (depth, layer, (u, z) shape)
    cut: list[shapely.Polygon] = []
    lines: list[tuple[str, list]] = []

    def to_view(outline):  # plan (x, y) -> (u, depth)
        return shapely.transform(outline, lambda p: p @ [[rx, -ry], [ry, rx]])

    def spans(shape) -> list[tuple[float, float]]:
        return [
            (p.bounds[0], p.bounds[2])
            for p in shapely.get_parts(shape)
            if not p.is_empty
        ]

    def seen(prisms) -> tuple[float, Any]:
        boxes, depth = [], FAR
        for outline, z0, z1 in prisms:
            part = to_view(outline).intersection(front)
            if part.area < 1e-6:
                continue
            depth = min(depth, part.bounds[1])
            boxes += [shapely.box(a, z0, b, z1) for a, b in spans(part) if b - a > 1e-6]
        return depth, shapely.union_all(boxes)

    def sliced(prisms) -> Any:
        if at is None:
            return shapely.Polygon()
        return shapely.union_all(
            [
                shapely.box(a, z0, b, z1)
                for outline, z0, z1 in prisms
                for a, b in spans(to_view(outline).intersection(plane))
                if b - a > 1e-6
            ]
        )

    for key, el in elements.items():
        if el.get("level") not in levels:
            continue
        elevation, height = levels[el["level"]]
        holes = [e for e in elements.values() if e.get("slab") == key]
        prisms = _prisms(el, elevation, height, holes)
        section = sliced(prisms)
        depth, shape = seen(prisms)
        if el["type"] == "wall":
            length = math.dist(el["start"], el["end"])
            half = el.get("thickness", 0.2) / 2
            along = (el["end"][0] - el["start"][0]) * rx + (
                el["end"][1] - el["start"][1]
            ) * ry
            for o in (e for e in elements.values() if e.get("wall") == key):
                z0 = elevation + o.get("sill", 0)
                z1 = z0 + o.get("height", 2.1)
                a, b = o["offset"], o["offset"] + o["width"]
                hole = _strip(el["start"], el["end"], a, b, half)
                opening = sliced([(hole, z0, z1)])
                if not opening.is_empty:
                    section = section.difference(opening)
                    if o["type"] == "window":  # the glass, seen in the cut
                        u = (opening.bounds[0] + opening.bounds[2]) / 2
                        lines.append(("A-GLAZ", [(u, z0), (u, z1)]))
                elif abs(along) > 1e-3 * length:  # not end-on
                    far, face = seen([(hole, z0, z1)])
                    if far < FAR:
                        items.append((depth - 1e-4, "A-ELEV-OPNG", face))
        cut += [p for p in shapely.get_parts(section) if p.area > 1e-6]
        if not shape.is_empty:
            items.append((depth, "A-ELEV", shape))

    # nearest first: each outline keeps only what nearer shapes do not cover
    # shortcut: one depth per element, so walls skewed to the view can hide wrongly
    covered = shapely.union_all(cut)
    for _, layer, shape in sorted(items, key=lambda i: i[0]):
        visible = shape.boundary.difference(covered.buffer(1e-5, join_style="mitre"))
        for part in shapely.get_parts(shapely.line_merge(visible)):
            if part.length > 1e-3:
                lines.append((layer, list(part.coords)))
        covered = covered.union(shape)
    return lines, cut


def _text(
    msp: Any, text: str, at: tuple, height: float, layer: str, centre=False
) -> None:
    entity = msp.add_text(text, height=height, dxfattribs={"layer": layer})
    align = TextEntityAlignment.MIDDLE_CENTER if centre else TextEntityAlignment.LEFT
    entity.set_placement(at, align=align)


def _dim(msp: Any, base: tuple, p1: tuple, p2: tuple, angle: float) -> None:
    msp.add_linear_dim(
        base=base,
        p1=p1,
        p2=p2,
        angle=angle,
        dxfattribs={"layer": "A-VIEW-DIMS"},
        override={"dimlfac": 1000, "dimdec": 0},
    ).render()


def _draw_view(
    msp: Any, view: tuple, marks: list[float], title: str, x: float, y: float
) -> None:
    """One elevation or section with its u = left edge at x and level 0 at y."""
    lines, cut = view
    points = [p for _, run in lines for p in run] + [
        p for s in cut for p in s.exterior.coords
    ]
    left, right = min(p[0] for p in points), max(p[0] for p in points)
    bottom, top = min(p[1] for p in points), max(p[1] for p in points)

    def at(u: float, z: float) -> tuple[float, float]:
        return (x + u - left, y + z)

    for layer, run in lines:
        msp.add_lwpolyline([at(*p) for p in run], dxfattribs={"layer": layer})
    for shape in cut:
        hatch = msp.add_hatch(dxfattribs={"layer": "A-SECT"})
        hatch.set_pattern_fill("ANSI31", scale=0.02)
        for ring in (shape.exterior, *shape.interiors):
            outline = [at(*p) for p in ring.coords]
            hatch.paths.add_polyline_path(outline, is_closed=True)
            msp.add_lwpolyline(
                outline, close=True, dxfattribs={"layer": "A-SECT", "lineweight": 50}
            )
    for z0, z1 in itertools.pairwise(marks):
        _dim(msp, at(left - 0.8, z0), at(left, z0), at(left, z1), 90)
    if len(marks) > 2:
        _dim(msp, at(left - 1.6, marks[0]), at(left, marks[0]), at(left, marks[-1]), 90)
    _dim(msp, at(left, bottom - 0.9), at(left, bottom), at(right, bottom), 0)
    for z in marks:  # level mark: leader, open triangle, value in metres
        tip = at(right + 1.0, z)
        attrs = {"layer": "A-LEVL"}
        msp.add_line(at(right + 0.2, z), (tip[0] + 1.6, tip[1]), dxfattribs=attrs)
        msp.add_lwpolyline([tip, (tip[0] - 0.2, tip[1] + 0.25), (tip[0] + 0.2, tip[1] + 0.25)], close=True, dxfattribs=attrs)  # fmt: skip
        _text(msp, "±0.000" if abs(z) < 5e-4 else f"{z:+.3f}", (tip[0] + 0.3, tip[1] + 0.3), 0.25, "A-LEVL")  # fmt: skip
    _text(msp, title, at((left + right) / 2, top + 0.9), 0.4, "A-SHEET", centre=True)


def _sheet(
    msp: Any, content: Any, name: str, title: str, number: int, total: int
) -> tuple:
    """Frame and title block around `content` (a bounding box); returns the sheet's bottom edge."""
    width, height = content.size.x, content.size.y
    # smallest scale number first, then the smallest paper that holds the drawing above the block
    scale, (pw, ph) = next(
        (s, f)
        for s in (100, 200, 500, 1000, 2000, 5000)
        for f in FORMATS
        if width <= (f[0] - 35) * s / 1000 and height <= (f[1] - 75) * s / 1000
    )
    k = scale / 1000  # model metres per paper millimetre
    x0 = content.center.x - (pw + 15) / 2 * k  # the drawing centred between the margins
    y0 = content.extmin.y - 65 * k - ((ph - 75) * k - height) / 2

    def p(x: float, y: float) -> tuple[float, float]:
        return (x0 + x * k, y0 + y * k)

    def rect(x, y, w, h, layer="A-SHEET") -> None:
        corners = [p(x, y), p(x + w, y), p(x + w, y + h), p(x, y + h)]
        msp.add_lwpolyline(corners, close=True, dxfattribs={"layer": layer})

    rect(0, 0, pw, ph, "A-SHEET-FRAME")
    rect(20, 5, pw - 25, ph - 10)
    bx, by = pw - 190, 5  # title block, 185 x 55
    rect(bx, by, 185, 55)
    columns = (0, 10, 20, 30, 40, 55, 65)
    for c in columns[1:]:
        msp.add_line(p(bx + c, by), p(bx + c, by + 55), dxfattribs={"layer": "A-SHEET"})
    for row in range(1, 11):
        msp.add_line(
            p(bx, by + 5 * row),
            p(bx + 65, by + 5 * row),
            dxfattribs={"layer": "A-SHEET"},
        )
    for head, left in zip(
        ("Изм.", "Кол.уч", "Лист", "№док.", "Подп.", "Дата"), columns
    ):
        _text(msp, head, p(bx + left + 1, by + 31), 2 * k, "A-SHEET")
    for x, y, w, h in (
        (65, 45, 120, 10),  # drawing code
        (65, 30, 120, 15),  # project
        (65, 15, 70, 15),  # building
        (65, 0, 70, 15),  # sheet content
        (135, 25, 15, 5), (150, 25, 15, 5), (165, 25, 20, 5),  # stage, sheet, sheets
        (135, 15, 15, 10), (150, 15, 15, 10), (165, 15, 20, 10),
        (135, 0, 50, 15),  # organisation
    ):  # fmt: skip
        rect(bx + x, by + y, w, h)
    for text, x, y, size in (
        (name, 125, 37.5, 5),
        (title, 100, 7.5, 3.5),
        (f"М 1:{scale}", 100, 22.5, 3.5),
        ("Стадия", 142.5, 27.5, 2.5),
        ("Лист", 157.5, 27.5, 2.5),
        ("Листов", 175, 27.5, 2.5),
        (str(number), 157.5, 20, 3.5),
        (str(total), 175, 20, 3.5),
    ):
        if text:
            _text(msp, text, p(bx + x, by + y), size * k, "A-SHEET", centre=True)
    return x0, y0


def add_sheets(
    drawing: Any, doc: dict[str, Any], name: str = "", cut: Cut | None = None
) -> None:
    """Frame the plans already in the drawing, then add an elevation sheet and a section sheet."""
    for layer, colour in LAYERS.items():
        drawing.layers.add(layer, color=colour)
    msp = drawing.modelspace()
    elements = doc["elements"]
    cut = cut or default_cut(elements)
    elevations = {side: project(doc, right) for side, right in SIDES.items()}
    if cut is None or not elevations["south"][0]:
        return
    levels = _levels(elements)
    marks = sorted(
        {z for base, height in levels.values() for z in (base, base + height)}
    )
    plans = bbox.extents(msp)

    def width(view) -> float:
        us = [p[0] for _, run in view[0] for p in run] + [
            u for s in view[1] for u in s.bounds[::2]
        ]
        return max(us) - min(us)

    def placed(draw) -> Any:
        before = len(msp)
        draw()
        return bbox.extents(list(msp)[before:])

    total = 3
    bottom = _sheet(msp, plans, name, "Планы этажей", 1, total)[1]
    row = marks[-1] + 6.0  # one row of elevations, with room for dimensions and titles
    column = max(width(v) for v in elevations.values()) + 8.0

    def elevation_views() -> None:
        for i, (side, view) in enumerate(elevations.items()):
            _draw_view(
                msp, view, marks, TITLES[side], (i % 2) * column, -(i // 2) * row
            )

    section = project(doc, *section_frame(cut))

    def section_view() -> None:
        _draw_view(msp, section, marks, "Разрез 1-1", 0, 0)

    sheets = [("Фасады", elevation_views)]
    if section[0] or section[1]:
        sheets.append(("Разрез 1-1", section_view))
        _mark_cut(msp, cut, plans)
    for number, (title, draw) in enumerate(sheets, start=2):
        # draw at the origin to measure, then move the sheet's drawing below the one before
        before = len(msp)
        content = placed(draw)
        new = list(msp)[before:]
        x0, y0 = plans.extmin.x, bottom - 40.0 - content.size.y
        for entity in new:
            entity.translate(x0 - content.extmin.x, y0 - content.extmin.y, 0)
        bottom = _sheet(msp, bbox.extents(new), name, title, number, total)[1]


def _mark_cut(msp: Any, cut: Cut, plans: Any) -> None:
    """The section's two end strokes and number on the first plan."""
    (px, py), (qx, qy) = cut
    length = math.dist(*cut)
    ux, uy = (qx - px) / length, (qy - py) / length
    for (x, y), out in ((cut[0], -1), (cut[1], 1)):
        a = (x + ux * out * 0.8, y + uy * out * 0.8)
        b = (x + ux * out * 1.6, y + uy * out * 1.6)
        msp.add_line(a, b, dxfattribs={"layer": "A-SECT", "lineweight": 70})
        # the arrow side of the stroke: the section looks left of p -> q
        _text(msp, "1", (b[0] - uy * 0.5, b[1] + ux * 0.5), 0.35, "A-SECT", centre=True)
