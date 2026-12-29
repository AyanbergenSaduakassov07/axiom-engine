"""Turn an uploaded IFC or DXF into model operations, for a human to review as a proposal.

The file is untrusted: it is parsed from memory, only allow-listed values reach the operations,
and whatever is not understood is counted in `skipped`, never dropped silently.
"""

import io
import itertools
import logging
import math
import re
from collections import Counter
from typing import Any

import ezdxf
import ezdxf.recover
import ezdxf.units
import ifcopenshell
import ifcopenshell.util.element
import ifcopenshell.util.placement
import ifcopenshell.util.unit
import numpy as np
import shapely

from app import model
from app.store import Refused, Store

MAX_BYTES = 20 * 1024 * 1024
FORMATS = ("ifc", "dxf")
DEFAULT_THICKNESS = 0.2
NEAR = 0.01  # metres: how far apart two drawn points may be and still meet
ID = re.compile(r"[A-Za-z0-9_-]{1,64}")
# layer name -> what is drawn on it; the first match wins
LAYER_KINDS = (
    ("wall", r"wall|стен"),
    ("door", r"door|двер"),
    ("window", r"glaz|window|wind|окн"),
    ("column", r"col|колон"),
    ("slab", r"flor|floor|slab|перекр"),
    ("roof", r"roof|кровл"),
    ("space", r"area|room|space|помещ"),
    ("grid", r"grid|axis|оси"),
)


class _Draft:
    """Operations collected from a file, with ids that do not collide with the model."""

    def __init__(self, taken: set[str]) -> None:
        self.ops: list[dict[str, Any]] = []
        self.taken = set(taken)
        self.used: set[int] = set()  # IFC entities already accounted for
        self.skipped: Counter[str] = Counter()
        self.notes: list[str] = []
        self._numbers = itertools.count(1)

    def add(self, op: str, wanted: str | None = None, **fields: Any) -> str:
        name = wanted if wanted and ID.fullmatch(wanted) else None
        while name is None or name in self.taken:
            name = f"imp_{op.split('.')[0]}{next(self._numbers)}"
        self.taken.add(name)
        self.ops.append({"op": op, "id": name, **fields})
        return name

    def label(self, element_id: str, key: str, value: Any) -> None:
        if value and str(value) != element_id:
            self.ops.append(
                {
                    "op": "property.set",
                    "id": element_id,
                    "name": key,
                    "value": str(value)[:80],
                }
            )


def _xy(point: Any) -> list[float]:
    return [round(float(point[0]), 4) + 0.0, round(float(point[1]), 4) + 0.0]


# ---- IFC ----------------------------------------------------------------------------------------


def _prism(product: Any, scale: float) -> tuple[np.ndarray, np.ndarray] | None:
    """World coordinates (m) of a single extruded solid: its base ring and its far ring."""
    # shortcut: only extrusions (with clippings) are read; BRep, mapped and multi-solid bodies
    # are reported as skipped. Use ifcopenshell.geom if real files lose too much this way.
    shape = product.Representation
    bodies = [
        r
        for r in (shape.Representations if shape else [])
        if r.RepresentationIdentifier == "Body"
    ]
    if not bodies or len(bodies[0].Items) != 1:
        return None
    item = bodies[0].Items[0]
    while item.is_a("IfcBooleanResult"):
        item = item.FirstOperand
    if not item.is_a("IfcExtrudedAreaSolid"):
        return None
    ring = _profile(item.SweptArea)
    if ring is None:
        return None
    matrix = ifcopenshell.util.placement.get_local_placement(product.ObjectPlacement)
    if item.Position:
        matrix = matrix @ ifcopenshell.util.placement.get_axis2placement(item.Position)
    base = np.array([[x, y, 0.0, 1.0] for x, y in ring])
    direction = np.array(item.ExtrudedDirection.DirectionRatios, dtype=float)
    offset = direction / np.linalg.norm(direction) * item.Depth
    far = base + [*offset, 0.0]
    return (matrix @ base.T).T[:, :3] * scale, (matrix @ far.T).T[:, :3] * scale


def _profile(profile: Any) -> list[tuple[float, float]] | None:
    """Corner points of a straight-sided profile in its own 2D coordinates."""
    if profile.is_a() == "IfcRectangleProfileDef":
        w, d = profile.XDim / 2, profile.YDim / 2
        ring = [(-w, -d), (w, -d), (w, d), (-w, d)]
        if not profile.Position:
            return ring
        m = ifcopenshell.util.placement.get_axis2placement(profile.Position)
        return [tuple((m @ [x, y, 0.0, 1.0])[:2]) for x, y in ring]
    if not profile.is_a("IfcArbitraryClosedProfileDef"):
        return None
    ring = _curve(profile.OuterCurve)
    if ring and len(ring) > 1 and math.dist(ring[0], ring[-1]) < 1e-6:
        ring = ring[:-1]
    return ring if ring and len(ring) >= 3 else None


def _curve(curve: Any) -> list[tuple[float, float]] | None:
    if curve.is_a("IfcPolyline"):
        return [tuple(p.Coordinates[:2]) for p in curve.Points]
    if curve.is_a("IfcIndexedPolyCurve"):
        if any(s.is_a("IfcArcIndex") for s in curve.Segments or []):
            return None
        return [tuple(p[:2]) for p in curve.Points.CoordList]
    return None


def _vertical(prism: tuple[np.ndarray, np.ndarray]) -> float | None:
    """Height of a prism extruded straight up or down, else None."""
    step = prism[1][0] - prism[0][0]
    return float(abs(step[2])) if np.hypot(step[0], step[1]) < 0.001 else None


def _direction(wall: Any, base: np.ndarray) -> np.ndarray:
    """Unit vector along the wall: its axis curve, else its local X, else the longest side."""
    matrix = ifcopenshell.util.placement.get_local_placement(wall.ObjectPlacement)
    for rep in wall.Representation.Representations:
        if rep.RepresentationIdentifier == "Axis" and len(rep.Items) == 1:
            points = _curve(rep.Items[0])
            if points and len(points) == 2 and math.dist(*points) > 0:
                v = matrix[:2, :2] @ np.subtract(points[1], points[0])
                return v / np.linalg.norm(v)
    u = matrix[:2, 0] / np.linalg.norm(matrix[:2, 0])
    if _fill(base, u) > 0.99:
        return u
    rect = shapely.Polygon(base[:, :2]).minimum_rotated_rectangle
    corners = np.array(rect.exterior.coords)[:3]
    side = max(corners[1] - corners[0], corners[2] - corners[1], key=np.linalg.norm)
    return side / np.linalg.norm(side)


def _fill(base: np.ndarray, u: np.ndarray) -> float:
    """How much of its bounding box along `u` the outline covers (1 for a rectangle)."""
    along = base[:, :2] @ u
    across = base[:, :2] @ np.array([-u[1], u[0]])
    box = np.ptp(along) * np.ptp(across)
    return shapely.Polygon(base[:, :2]).area / box if box > 0 else 0.0


def _ifc_wall(
    draft: _Draft, wall: Any, level: str, height: float, scale: float
) -> str | None:
    prism = _prism(wall, scale)
    tall = _vertical(prism) if prism else None
    if not tall:
        return "no extruded body"
    base = prism[0]
    u = _direction(wall, base)
    if _fill(base, u) < 0.9:  # mitred ends pass, curved and L-shaped walls do not
        return "not a straight wall"
    n = np.array([-u[1], u[0]])
    along, across = base[:, :2] @ u, base[:, :2] @ n
    centre = (across.min() + across.max()) / 2
    fields: dict[str, Any] = {
        "level": level,
        "start": _xy(u * along.min() + n * centre),
        "end": _xy(u * along.max() + n * centre),
        "thickness": round(float(np.ptp(across)), 4),
        "external": bool(
            ifcopenshell.util.element.get_pset(wall, "Pset_WallCommon", "IsExternal")
        ),
    }
    if abs(tall - height) > NEAR:
        fields["height"] = round(tall, 4)
    wall_id = draft.add("wall.create", wall.Name, **fields)
    draft.label(wall_id, "name", wall.Description)
    floor = min(base[:, 2].min(), prism[1][:, 2].min())
    for rel in wall.HasOpenings:
        _ifc_opening(
            draft,
            rel.RelatedOpeningElement,
            wall_id,
            u,
            along.min(),
            floor,
            scale,
        )
    return None


def _ifc_opening(
    draft: _Draft,
    hole: Any,
    wall_id: str,
    u: np.ndarray,
    start: float,
    floor: float,
    scale: float,
) -> None:
    fillers = [r.RelatedBuildingElement for r in hole.HasFillings]
    if len(fillers) != 1 or not (
        fillers[0].is_a("IfcDoor") or fillers[0].is_a("IfcWindow")
    ):
        draft.skipped["wall opening without one door or window"] += 1
        return
    filler = fillers[0]
    prism = _prism(hole, scale)
    if prism is None:
        return  # the unconsumed door or window is counted with the other elements
    points = np.vstack(prism)
    along, z = points[:, :2] @ u, points[:, 2]
    kind = "door" if filler.is_a("IfcDoor") else "window"
    fields: dict[str, Any] = {
        "wall": wall_id,
        "offset": round(max(float(along.min() - start), 0.0), 4),
        "width": round(float(np.ptp(along)), 4),
        "height": round(float(np.ptp(z)), 4),
    }
    if kind == "window":
        fields["sill"] = round(max(float(z.min() - floor), 0.0), 4)
    opening = draft.add(f"{kind}.create", filler.Name, **fields)
    draft.used.add(filler.id())
    draft.label(opening, "name", filler.Description)
    if kind == "door":
        rating = ifcopenshell.util.element.get_pset(
            filler, "Pset_DoorCommon", "FireRating"
        )
        draft.label(opening, "fire_rating", rating)


def _ifc_area(
    draft: _Draft, item: Any, level: str, _height: float, scale: float
) -> str | None:
    """Slabs, roofs, spaces and columns: a vertical extrusion seen from above."""
    prism = _prism(item, scale)
    tall = _vertical(prism) if prism else None
    if not tall:
        return "no extruded body"
    points = [_xy(p) for p in prism[0]]
    if item.is_a("IfcSlab"):
        kind = "roof" if item.PredefinedType == "ROOF" else "slab"
        element = draft.add(
            f"{kind}.create",
            item.Name,
            level=level,
            points=points,
            thickness=round(tall, 4),
        )
        draft.label(element, "name", item.Description)
    elif item.is_a("IfcSpace"):
        name = str(item.LongName or item.Name or "Space")[:80]
        draft.add("space.create", item.Name, level=level, name=name, points=points)
    else:  # column: the model has axis-aligned rectangles only
        xs, ys = sorted(p[0] for p in points), sorted(p[1] for p in points)
        w, d = xs[-1] - xs[0], ys[-1] - ys[0]
        if len(points) != 4 or shapely.Polygon(points).area < 0.99 * w * d:
            return "rotated or not rectangular"
        element = draft.add(
            "column.create",
            item.Name,
            level=level,
            at=_xy(((xs[0] + xs[-1]) / 2, (ys[0] + ys[-1]) / 2)),
            width=round(w, 4),
            depth=round(d, 4),
            height=round(tall, 4),
        )
        draft.label(element, "name", item.Description)
    return None


def _ifc_grids(draft: _Draft, ifc: Any, scale: float) -> None:
    for grid in ifc.by_type("IfcGrid"):
        matrix = ifcopenshell.util.placement.get_local_placement(grid.ObjectPlacement)
        for axis in [
            *grid.UAxes,
            *grid.VAxes,
            *(getattr(grid, "WAxes", None) or []),
        ]:
            points = _curve(axis.AxisCurve)
            if not points or len(points) != 2:
                draft.skipped["grid axis that is not a straight line"] += 1
                continue
            start, end = (
                _xy((matrix @ [x, y, 0.0, 1.0])[:2] * scale) for x, y in points
            )
            name = str(axis.AxisTag or "?")[:8]
            draft.add("grid.create", None, name=name, start=start, end=end)


def _storey_of(item: Any) -> Any:
    parent = ifcopenshell.util.element.get_container(
        item
    ) or ifcopenshell.util.element.get_aggregate(item)
    return parent if parent and parent.is_a("IfcBuildingStorey") else None


def _ifc_levels(draft: _Draft, ifc: Any, scale: float) -> dict[int, tuple[str, float]]:
    storeys = sorted(ifc.by_type("IfcBuildingStorey"), key=lambda s: s.Elevation or 0.0)
    levels = {}
    for storey, above in itertools.zip_longest(storeys, storeys[1:]):
        if above:
            height = ((above.Elevation or 0.0) - (storey.Elevation or 0.0)) * scale
        else:  # the top storey has nothing above it: take its tallest wall
            walls = [
                w for w in ifc.by_type("IfcWall") if _storey_of(w) == storey
            ]  # fmt: skip
            prisms = [p for p in (_prism(w, scale) for w in walls) if p]
            height = max((_vertical(p) or 0.0 for p in prisms), default=0.0) or 3.0
        fitted = round(min(max(height, 2.4), 12.0), 4)
        if abs(fitted - height) > NEAR:
            draft.notes.append(f"a storey height of {height:.2f} m became {fitted:g} m")
        level = draft.add("level.create", storey.Name, height=fitted)
        draft.label(level, "name", storey.Name)
        levels[storey.id()] = (level, fitted)
    return levels


def _from_ifc(draft: _Draft, data: bytes) -> None:
    ifc = ifcopenshell.file.from_string(data.decode("utf-8", errors="replace"))
    if not ifc.by_type("IfcProject"):
        raise Refused("could not read this as an IFC file")
    scale = ifcopenshell.util.unit.calculate_unit_scale(ifc)
    levels = _ifc_levels(draft, ifc, scale)
    for item in ifc.by_type("IfcElement") + ifc.by_type("IfcSpace"):
        if item.is_a("IfcFeatureElement") or not (
            item.is_a("IfcWall")
            or item.is_a("IfcSlab")
            or item.is_a("IfcColumn")
            or item.is_a("IfcSpace")
        ):
            continue
        storey = _storey_of(item)
        if storey is None:
            reason = "not on a storey"
        else:
            level, height = levels[storey.id()]
            read = _ifc_wall if item.is_a("IfcWall") else _ifc_area
            reason = read(draft, item, level, height, scale)
        draft.used.add(item.id())
        if reason:
            draft.skipped[f"{item.is_a()}: {reason}"] += 1
    for item in ifc.by_type("IfcElement"):
        if item.id() not in draft.used and not item.is_a("IfcFeatureElement"):
            draft.skipped[item.is_a()] += 1
    _ifc_grids(draft, ifc, scale)


# ---- DXF ----------------------------------------------------------------------------------------


class _Line:
    """One straight wall line: what is solid and what is open along it."""

    def __init__(self, u: np.ndarray, across: float, thickness: float) -> None:
        self.u, self.n = u, np.array([-u[1], u[0]])
        self.across, self.thickness = across, thickness
        self.solids: list[tuple[float, float]] = []
        self.openings: list[tuple[float, float, str]] = []

    def span(self, points: Any) -> tuple[float, float]:
        along = np.asarray(points) @ self.u
        return float(along.min()), float(along.max())

    def holds(self, points: Any, u: np.ndarray, thickness: float) -> bool:
        centre = np.mean(np.asarray(points) @ self.n)
        return bool(
            abs(u[0] * self.u[1] - u[1] * self.u[0]) < 0.001
            and abs(centre - self.across) < NEAR
            and abs(thickness - self.thickness) < NEAR
        )


def _rectangle(points: list[np.ndarray]) -> list[tuple[np.ndarray, float, float]]:
    """(direction, length, thickness) both ways round, longer side first; [] if not a rectangle."""
    if len(points) != 4:
        return []
    a, b, c, d = points
    one, two = b - a, c - b
    lone, ltwo = float(np.linalg.norm(one)), float(np.linalg.norm(two))
    if min(lone, ltwo) < NEAR or abs(one @ two) > NEAR * max(lone, ltwo):
        return []
    if np.linalg.norm(a + two - d) > NEAR:
        return []
    both = [(one / lone, lone, ltwo), (two / ltwo, ltwo, lone)]
    return both if lone >= ltwo else both[::-1]


def _wall_lines(
    draft: _Draft, boxes: list[list[np.ndarray]], glazing: list[list[np.ndarray]]
) -> list[_Line]:
    lines: list[_Line] = []

    def line_for(points: list, choices: list) -> _Line:
        for u, _, thickness in choices:
            for line in lines:
                if line.holds(points, u, thickness):
                    return line
        u, _, thickness = choices[0]
        across = float(np.mean(np.asarray(points) @ np.array([-u[1], u[0]])))
        lines.append(_Line(u, across, thickness))
        return lines[-1]

    # windows first: their boxes fix the direction of walls that are only short stubs
    for points in glazing:
        choices = _rectangle(points)
        if not choices:
            draft.skipped["window outline that is not a rectangle"] += 1
            continue
        line = line_for(points, choices)
        line.openings.append((*line.span(points), "window"))
    for points in sorted(
        boxes, key=lambda p: -_rectangle(p)[0][1] / _rectangle(p)[0][2]
    ):
        line = line_for(points, _rectangle(points))
        line.solids.append(line.span(points))
    return lines


def _place_door(lines: list[_Line], hinge: np.ndarray, ends: list) -> bool:
    """A swing arc: one of its two radii runs along the wall face from the hinge."""
    for end in ends:
        radius = end - hinge
        for line in lines:
            if abs(radius @ line.n) > NEAR:
                continue
            side = float(hinge @ line.n) - line.across
            if abs(side) > line.thickness / 2 + NEAR:
                continue
            start, stop = line.span([hinge, end])
            if any(
                abs(a - stop) < NEAR or abs(b - start) < NEAR
                for a, b, *_ in line.solids + line.openings
            ):
                line.openings.append((start, stop, "door"))
                return True
    return False


def _walls_from(draft: _Draft, level: str, line: _Line) -> None:
    pieces = sorted(line.solids + [(a, b) for a, b, _ in line.openings])
    runs: list[list[float]] = []
    for start, stop in pieces:
        if runs and start <= runs[-1][1] + NEAR:
            runs[-1][1] = max(runs[-1][1], stop)
        else:
            runs.append([start, stop])
    for start, stop in runs:
        wall = draft.add(
            "wall.create",
            level=level,
            start=_xy(line.u * start + line.n * line.across),
            end=_xy(line.u * stop + line.n * line.across),
            thickness=round(line.thickness, 4),
        )
        for a, b, kind in line.openings:
            if start - NEAR <= a and b <= stop + NEAR:
                offset = round(max(a - start, 0.0), 4)
                draft.add(
                    f"{kind}.create", wall=wall, offset=offset, width=round(b - a, 4)
                )


class _Drawing:
    """Modelspace entities sorted by what their layer says they are."""

    def __init__(self, draft: _Draft, scale: float) -> None:
        self.draft, self.scale = draft, scale
        self.boxes: list[list[np.ndarray]] = []
        self.glazing: list[list[np.ndarray]] = []
        self.doors: list[tuple[np.ndarray, list]] = []
        self.door_lines: list[tuple[np.ndarray, np.ndarray]] = []
        self.segments: list[tuple[np.ndarray, np.ndarray]] = []
        self.areas: list[tuple[str, list[np.ndarray]]] = []
        self.texts: list[tuple[str | None, str, np.ndarray]] = []
        self.axes: list[tuple[np.ndarray, np.ndarray]] = []
        self.bubbles = 0
        self.window_lines = 0

    def point(self, p: Any) -> np.ndarray:
        return np.array([p[0], p[1]], dtype=float) * self.scale

    def read(self, e: Any) -> None:
        layer = e.dxf.layer
        kind = next(
            (
                k
                for k, pattern in LAYER_KINDS
                if re.search(pattern, layer, re.IGNORECASE)
            ),
            None,
        )
        dxftype = e.dxftype()
        if dxftype == "TEXT":
            self.texts.append((kind, e.dxf.text, self.point(e.get_placement()[1])))
            return
        if dxftype == "LINE":
            ends = (self.point(e.dxf.start), self.point(e.dxf.end))
            if kind == "wall":
                self.segments.append(ends)
                return
            if kind == "grid":
                self.axes.append(ends)
                return
            if kind == "door":
                self.door_lines.append(ends)
                return
            if kind == "window":
                self.window_lines += 1
                return
        if (
            dxftype == "LWPOLYLINE"
            and not any(b for (b,) in e.get_points("b"))
            and self.polyline(kind, [self.point(p) for p in e.vertices_in_wcs()], e)
        ):
            return
        if dxftype == "ARC" and kind == "door":
            centre = self.point(e.ocs().to_wcs(e.dxf.center))
            ends = [self.point(e.start_point), self.point(e.end_point)]
            self.doors.append((centre, ends))
            return
        if dxftype == "CIRCLE" and kind == "grid":
            self.bubbles += 1
            return
        self.draft.skipped[f"{dxftype} on layer {layer[:40]}"] += 1

    def polyline(self, kind: str | None, points: list, e: Any) -> bool:
        closed = bool(e.closed)
        if len(points) > 3 and np.linalg.norm(points[0] - points[-1]) < NEAR:
            points, closed = points[:-1], True
        if kind == "wall" and closed:
            if _rectangle(points):
                self.boxes.append(points)
                return True
            return False
        if kind == "wall":
            self.segments.extend(itertools.pairwise(points))
            return True
        if kind == "window" and closed:
            self.glazing.append(points)
            return True
        if kind in ("slab", "roof", "space", "column") and closed:
            self.areas.append((kind, points))
            return True
        return False

    def build(self, level: str) -> None:
        draft = self.draft
        lines = _wall_lines(draft, self.boxes, self.glazing)
        leaves = 0
        for hinge, ends in self.doors:
            if _place_door(lines, hinge, ends):
                leaves += 1  # the arc's leaf line belongs to this door
            else:
                draft.skipped["door swing that meets no wall"] += 1
        for line in lines:
            _walls_from(draft, level, line)
        single = 0
        for a, b in self.segments:
            if np.linalg.norm(b - a) >= 0.1:
                draft.add("wall.create", level=level, start=_xy(a), end=_xy(b))
                single += 1
            else:
                draft.skipped["wall line shorter than 0.1 m"] += 1
        if single:
            draft.notes.append(
                f"{single} single lines read as wall centrelines, {DEFAULT_THICKNESS} m thick"
            )
        spare = len(self.door_lines) - leaves
        if spare > 0:
            draft.skipped["LINE on a door layer"] += spare
        spare = self.window_lines - len(self.glazing)
        if spare > 0:
            draft.skipped["LINE on a window layer"] += spare
        used = self.build_areas(level) | self.build_grid()
        if len(self.texts) > len(used):
            draft.skipped["TEXT"] += len(self.texts) - len(used)

    def build_areas(self, level: str) -> set[int]:
        used: set[int] = set()
        for kind, points in self.areas:
            ring = [_xy(p) for p in points]
            if kind == "column":
                xs, ys = sorted(p[0] for p in ring), sorted(p[1] for p in ring)
                w, d = xs[-1] - xs[0], ys[-1] - ys[0]
                if len(ring) != 4 or shapely.Polygon(ring).area < 0.99 * w * d:
                    self.draft.skipped["column rotated or not rectangular"] += 1
                    continue
                at = _xy(((xs[0] + xs[-1]) / 2, (ys[0] + ys[-1]) / 2))
                self.draft.add(
                    "column.create",
                    level=level,
                    at=at,
                    width=round(w, 4),
                    depth=round(d, 4),
                )
            elif kind == "space":
                shape = shapely.Polygon(ring) if len(ring) >= 3 else shapely.Polygon()
                name = "Room"
                for index, (on, text, at) in enumerate(self.texts):
                    if on == "space" and shape.covers(shapely.Point(at)):
                        name = text[:80] or name
                        used.add(index)
                        break
                self.draft.add(
                    "space.create", name, level=level, name=name, points=ring
                )
            else:
                self.draft.add(f"{kind}.create", level=level, points=ring)
        return used

    def build_grid(self) -> set[int]:
        used: set[int] = set()
        seen: set[tuple] = set()
        labels = [
            (i, t, at) for i, (on, t, at) in enumerate(self.texts) if on == "grid"
        ]
        for a, b in self.axes:
            near = min(
                labels,
                key=lambda x: min(np.linalg.norm(x[2] - a), np.linalg.norm(x[2] - b)),
                default=None,
            )
            name = near[1][:8] if near and near[1] else str(len(seen) + 1)
            if near:
                used.add(near[0])
            key = (name, *_xy(a), *_xy(b))
            if key not in seen:
                seen.add(key)
                self.draft.add("grid.create", name=name, start=_xy(a), end=_xy(b))
        if self.bubbles > len(self.axes):
            self.draft.skipped["CIRCLE on a grid layer"] += self.bubbles - len(
                self.axes
            )
        return used


def _from_dxf(draft: _Draft, data: bytes) -> None:
    drawing, _ = ezdxf.recover.read(io.BytesIO(data))
    if drawing.units:
        scale = ezdxf.units.conversion_factor(drawing.units, ezdxf.units.M)
    else:
        scale = 0.001
        draft.notes.append("the drawing states no units: read as millimetres")
    sheet = _Drawing(draft, scale)
    entities = list(drawing.modelspace())
    if len(entities) > 20 * model.MAX_OPERATIONS:
        raise Refused(f"the drawing has {len(entities)} objects: too many to import")
    for entity in entities:
        sheet.read(entity)
    paper = sum(
        len(layout) for layout in drawing.layouts if layout.name != "Model"
    )  # fmt: skip
    if paper:
        draft.skipped["object on a paper sheet"] += paper
    level = draft.add("level.create", "L1")
    draft.notes.append("a DXF has no storeys: everything is on one new level")
    sheet.build(level)
    if len(draft.ops) == 1:
        draft.ops.clear()  # a level with nothing on it is not an import


# ---- shared -------------------------------------------------------------------------------------


def _recentre(draft: _Draft) -> None:
    """The model reaches 300 m from the origin; drawings in site coordinates are moved to it."""
    points = [
        p
        for op in draft.ops
        for p in [
            *(op[k] for k in ("start", "end", "at") if k in op),
            *op.get("points", []),
        ]
    ]
    if not any(abs(v) > 300 for p in points for v in p):
        return
    dx, dy = (math.floor(min(p[i] for p in points)) for i in (0, 1))
    for p in points:  # the lists are the ones held by the operations
        p[0], p[1] = round(p[0] - dx, 4), round(p[1] - dy, 4)
    draft.notes.append(f"moved by ({-dx}, {-dy}) m to be near the origin")


def _accepted(draft: _Draft, doc: dict[str, Any]) -> list[dict[str, Any]]:
    """Keep the operations the model takes, one by one, and count the rest with the reason."""
    if len(draft.ops) > model.MAX_OPERATIONS:
        raise Refused(
            f"the file needs {len(draft.ops)} changes; one import takes at most "
            f"{model.MAX_OPERATIONS}. Split the file, for example one storey at a time."
        )
    if len(doc["elements"]) + len(draft.ops) > model.MAX_ELEMENTS:
        raise Refused(f"the model would exceed {model.MAX_ELEMENTS} elements")
    kept = []
    for op in draft.ops:
        try:
            doc = model.apply(doc, [op])
        except model.OperationError as exc:
            reason = re.sub(r"^invalid operation at 0\.|'[^']*'|\(.*\)", "", str(exc))
            draft.skipped[f"{op['op']} refused:{' '.join(['', *reason.split()])}"] += 1
        else:
            kept.append(op)
    return kept


def _summary(skipped: Counter[str], limit: int) -> str:
    parts, rest = [], 0
    for reason, count in skipped.most_common():
        part = f"{count} x {reason}"
        if rest or len("; ".join([*parts, part])) > limit:
            rest += count
        else:
            parts.append(part)
    return "; ".join(parts + ([f"{rest} others"] if rest else []))


def parse(fmt: str, data: bytes, doc: dict[str, Any]) -> _Draft:
    """Operations for `doc` from the file; `draft.ops` holds only those the model accepts."""
    if fmt not in FORMATS:
        raise Refused("only IFC and DXF files can be imported")
    if len(data) > MAX_BYTES:
        raise Refused(f"the file is larger than {MAX_BYTES // 1024 // 1024} MB")
    draft = _Draft(set(doc["elements"]))
    try:
        (_from_ifc if fmt == "ifc" else _from_dxf)(draft, data)
        _recentre(draft)
        draft.ops = _accepted(draft, doc)
    except Refused:
        raise
    except Exception as exc:  # untrusted input: any parser failure, no internals shown
        logging.getLogger(__name__).warning("import failed", exc_info=True)
        raise Refused(f"could not read this as an {fmt.upper()} file") from exc
    return draft


def propose_import(
    store: Store, project_id: str, fmt: str, data: bytes, author: str
) -> dict[str, Any]:
    """Put the file's content up for review; nothing changes until a human approves it."""
    project = store.project(project_id)
    if any(p["state"] == "AWAITING_APPROVAL" for p in project["proposals"]):
        raise Refused("approve or reject the waiting proposal first")
    draft = parse(fmt, data, project["model"])
    skipped = _summary(draft.skipped, 350)
    if not draft.ops:
        raise Refused(
            "nothing in this file could be imported"
            + (f". Not imported: {skipped}" if skipped else "")
        )
    note = f"Imported from {fmt.upper()}."
    note += f" Not imported: {skipped}." if skipped else " Nothing was skipped."
    note += "".join(f" Note: {n}." for n in dict.fromkeys(draft.notes))
    proposal = store.propose(project_id, project["head"], draft.ops, author, note)
    return {
        "proposal_id": proposal["id"],
        "skipped": dict(draft.skipped),
        "notes": draft.notes,
    }
