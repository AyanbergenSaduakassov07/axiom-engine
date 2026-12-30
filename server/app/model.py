"""The building as typed elements, and the only operations that may change it.

A revision is this document; IFC is generated from it (ifc.py). Element ids are chosen by the
caller, so later operations and other agents can refer to an element before it is applied.
"""

import copy
import itertools
import math
from collections.abc import Callable
from typing import Annotated, Any, Literal

import shapely
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from app.wall_types import WallTypeId
from app.wall_types import thickness as type_thickness

TOL = 0.001
MAX_OPERATIONS = 500
MAX_ELEMENTS = 5000
MAX_COORD = 300  # metres from the origin
MAX_RISER = 0.19
GOING = (0.22, 0.4)
# allowed width per element type, the same limits as the create operations and the IFC writer
WIDTHS = {"door": (0.3, 6), "window": (0.3, 6), "column": (0.1, 3), "beam": (0.1, 2), "stair": (0.8, 4)}  # fmt: skip

Id = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")]
Coord = Annotated[float, Field(ge=-MAX_COORD, le=MAX_COORD, allow_inf_nan=False)]
Point = tuple[Coord, Coord]
Polygon = Annotated[list[Point], Field(min_length=3, max_length=100)]


class OperationError(ValueError):
    """A change the model refuses; the message says what and why."""


class Op(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LevelCreate(Op):
    op: Literal["level.create"]
    id: Id
    height: float = Field(3.0, ge=2.4, le=12)


class WallCreate(Op):
    op: Literal["wall.create"]
    id: Id
    level: Id
    start: Point
    end: Point
    thickness: float = Field(0.2, ge=0.05, le=1.5)
    height: float | None = Field(None, ge=0.3, le=12)
    external: bool = False
    wall_type: WallTypeId | None = None  # layers; the thickness then follows from them


class WallType(Op):
    """Give a wall a layered type, or null to take it away and keep the thickness."""

    op: Literal["wall.type"]
    id: Id
    wall_type: WallTypeId | None


class WallMove(Op):
    op: Literal["wall.move"]
    id: Id
    dx: Coord
    dy: Coord


class SlabCreate(Op):
    op: Literal["slab.create", "roof.create"]
    id: Id
    level: Id
    points: Polygon
    thickness: float = Field(0.25, ge=0.05, le=2)


class DoorCreate(Op):
    op: Literal["door.create"]
    id: Id
    wall: Id
    offset: float = Field(ge=0, le=300)
    width: float = Field(0.9, ge=0.3, le=6)
    height: float = Field(2.1, ge=0.3, le=6)


class WindowCreate(Op):
    op: Literal["window.create"]
    id: Id
    wall: Id
    offset: float = Field(ge=0, le=300)
    width: float = Field(1.5, ge=0.3, le=6)
    height: float = Field(1.5, ge=0.3, le=6)
    sill: float = Field(0.9, ge=0, le=6)


class ColumnCreate(Op):
    op: Literal["column.create"]
    id: Id
    level: Id
    at: Point
    width: float = Field(0.4, ge=0.1, le=3)
    depth: float = Field(0.4, ge=0.1, le=3)
    height: float | None = Field(None, ge=0.5, le=12)


class BeamCreate(Op):
    """A beam under the ceiling of its level."""

    op: Literal["beam.create"]
    id: Id
    level: Id
    start: Point
    end: Point
    width: float = Field(0.3, ge=0.1, le=2)
    depth: float = Field(0.5, ge=0.1, le=3)


class StairCreate(Op):
    """One straight flight from `start` on `level` to `end` on the next level above."""

    op: Literal["stair.create"]
    id: Id
    level: Id
    start: Point
    end: Point
    width: float = Field(1.2, ge=0.8, le=4)


class Rotate(Op):
    op: Literal["element.rotate"]
    id: Id
    centre: Point
    angle: float = Field(ge=-360, le=360, allow_inf_nan=False)  # degrees, anticlockwise


class Mirror(Op):
    op: Literal["element.mirror"]
    id: Id
    axis: tuple[Point, Point]
    new_id: Id | None = None  # keep the original and add its mirror image


class Offset(Op):
    """A parallel copy of a wall, beam or axis; positive distance is left of start to end."""

    op: Literal["element.offset"]
    id: Id
    distance: float = Field(ge=-300, le=300, allow_inf_nan=False)
    new_id: Id
    name: str | None = Field(None, min_length=1, max_length=8)  # axes only


class Corner(Op):
    """Trim or extend two walls so their centre lines meet in one corner."""

    op: Literal["wall.corner"]
    id: Id
    other: Id


class OpeningCreate(Op):
    """A hole through a slab or roof, such as above a stair."""

    op: Literal["opening.create"]
    id: Id
    slab: Id
    points: Polygon


class GridCreate(Op):
    """A named axis line, the reference every construction drawing starts from."""

    op: Literal["grid.create"]
    id: Id
    name: str = Field(min_length=1, max_length=8)
    start: Point
    end: Point


class Shift(Op):
    op: Literal["element.move", "element.copy"]
    id: Id
    dx: Coord
    dy: Coord
    new_id: Id | None = None  # element.copy only


class SpaceCreate(Op):
    op: Literal["space.create"]
    id: Id
    level: Id
    name: str = Field(min_length=1, max_length=80)
    points: Polygon


class PropertySet(Op):
    op: Literal["property.set"]
    id: Id
    name: Literal["fire_rating", "name"]
    value: str = Field(min_length=1, max_length=80)


# which dimensions each element type has
EDITABLE = {
    "wall": {"thickness", "height"},
    "slab": {"thickness"},
    "roof": {"thickness"},
    "door": {"width", "height", "offset"},
    "window": {"width", "height", "offset", "sill"},
    "column": {"width", "depth", "height"},
    "beam": {"width", "depth"},
    "stair": {"width"},
}


class ElementSet(Op):
    op: Literal["element.set"]
    id: Id
    thickness: float | None = Field(None, ge=0.05, le=2)
    height: float | None = Field(None, ge=0.3, le=12)
    width: float | None = Field(None, ge=0.1, le=6)
    offset: float | None = Field(None, ge=0, le=300)
    sill: float | None = Field(None, ge=0, le=6)
    depth: float | None = Field(None, ge=0.1, le=3)


class Delete(Op):
    op: Literal["element.delete"]
    id: Id


Operation = Annotated[
    LevelCreate
    | WallCreate
    | WallMove
    | WallType
    | SlabCreate
    | DoorCreate
    | WindowCreate
    | SpaceCreate
    | ColumnCreate
    | GridCreate
    | BeamCreate
    | StairCreate
    | Shift
    | Rotate
    | Mirror
    | Offset
    | Corner
    | OpeningCreate
    | PropertySet
    | ElementSet
    | Delete,
    Field(discriminator="op"),
]
_OPERATIONS = TypeAdapter(list[Operation])
# element.set is held to the same limits as the operation that made the element
CREATE: dict[str, type[Op]] = {
    "wall": WallCreate,
    "slab": SlabCreate,
    "roof": SlabCreate,
    "door": DoorCreate,
    "window": WindowCreate,
    "column": ColumnCreate,
    "beam": BeamCreate,
    "stair": StairCreate,
}


def empty() -> dict[str, Any]:
    return {"elements": {}}


def stair_steps(height: float, run: float) -> tuple[int, float]:
    """Risers and going of a flight: as few risers as keep each at most MAX_RISER."""
    risers = math.ceil(height / MAX_RISER - 1e-9)
    going = run / risers
    if not GOING[0] - 1e-6 <= going <= GOING[1] + 1e-6:
        raise OperationError(
            f"a stair climbing {height:g} m needs a run between "
            f"{risers * GOING[0]:.2f} and {risers * GOING[1]:.2f} m, not {run:.2f} m"
        )
    return risers, going


def _on_segment(p: list[float], a: list[float], b: list[float]) -> bool:
    length = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    along = (p[0] - a[0]) * ux + (p[1] - a[1]) * uy
    across = abs((p[0] - a[0]) * uy - (p[1] - a[1]) * ux)
    return across < TOL and -TOL < along < length + TOL


def _move_wall(elements: dict[str, Any], wall_id: str, dx: float, dy: float) -> None:
    """Move a wall and drag along every corner on it (same level), so joints and rooms stay closed."""
    wall = elements.get(wall_id)
    if wall is None or wall["type"] != "wall":
        raise OperationError(f"wall.move: no wall '{wall_id}'")
    a, b = list(wall["start"]), list(wall["end"])

    def shift(p: list[float]) -> list[float]:
        return [round(p[0] + dx, 4), round(p[1] + dy, 4)] if _on_segment(p, a, b) else p

    for eid, el in elements.items():
        # a stair that touches the wall keeps its run; stretching it would change the steps
        if el.get("level") != wall["level"] or el["type"] == "stair":
            continue
        if "start" in el:
            start, end = list(el["start"]), list(el["end"])
            el["start"], el["end"] = shift(start), shift(end)
            if eid != wall_id and (el["start"] != start) != (el["end"] != end):
                _keep_openings(elements, eid, start, el)
        if "points" in el:
            el["points"] = [shift(p) for p in el["points"]]


def _keep_openings(
    elements: dict[str, Any], wall_id: str, old_start: list[float], wall: dict
) -> None:
    length = math.dist(wall["start"], wall["end"])
    if length < TOL:
        return  # _check refuses the collapsed wall
    ux = (wall["end"][0] - wall["start"][0]) / length
    uy = (wall["end"][1] - wall["start"][1]) / length
    moved = (wall["start"][0] - old_start[0]) * ux + (
        wall["start"][1] - old_start[1]
    ) * uy
    for el in elements.values():
        if el.get("wall") == wall_id:
            el["offset"] = round(el["offset"] - moved, 4)


def apply(doc: dict[str, Any], operations: list[dict[str, Any]]) -> dict[str, Any]:
    """Return a new document with the operations applied; the input is never modified."""
    if not 1 <= len(operations) <= MAX_OPERATIONS:
        raise OperationError(f"send between 1 and {MAX_OPERATIONS} operations")
    try:
        parsed = _OPERATIONS.validate_python(operations)
    except ValidationError as exc:
        err = exc.errors()[0]
        where = ".".join(str(part) for part in err["loc"])
        raise OperationError(f"invalid operation at {where}: {err['msg']}") from exc
    elements = copy.deepcopy(doc["elements"])
    for op in parsed:
        if isinstance(op, WallMove):
            _move_wall(elements, op.id, op.dx, op.dy)
        elif isinstance(op, WallType):
            _set_wall_type(elements, op)
        elif isinstance(op, Shift):
            _shift(elements, op)
        elif isinstance(op, Rotate):
            _rotate(elements, op)
        elif isinstance(op, Mirror):
            _mirror(elements, op)
        elif isinstance(op, Offset):
            _offset(elements, op)
        elif isinstance(op, Corner):
            _corner(elements, op)
        elif isinstance(op, Delete):
            if elements.pop(op.id, None) is None:
                raise OperationError(f"element.delete: no element '{op.id}'")
        elif isinstance(op, ElementSet):
            el = elements.get(op.id)
            values = op.model_dump(exclude={"op", "id"}, exclude_none=True)
            if (
                el is None
                or not values
                or not set(values) <= EDITABLE.get(el["type"], set())
            ):
                raise OperationError(f"element.set: '{op.id}' has no such dimension")
            merged = {**el, **values}
            _check_dimensions(op.id, merged)
            elements[op.id] = merged
        elif isinstance(op, PropertySet):
            el = elements.get(op.id)
            if el is None or (op.name == "fire_rating" and el["type"] != "door"):
                raise OperationError(f"property.set: '{op.id}' cannot take {op.name}")
            el[op.name] = op.value
        else:
            if op.id in elements:
                raise OperationError(f"{op.op}: id '{op.id}' is already used")
            data = op.model_dump(mode="json", exclude={"op", "id"}, exclude_none=True)
            if "wall_type" in data and "thickness" not in op.model_fields_set:
                data["thickness"] = type_thickness(data["wall_type"])
            elements[op.id] = {"type": op.op.split(".")[0], **data}
    deleted = {op.get("id") for op in operations if op.get("op") == "element.delete"}
    _check(elements, saved_stuck=_top_level_stairs(doc["elements"]) - deleted)
    return {"elements": elements}


def _set_wall_type(elements: dict[str, Any], op: WallType) -> None:
    el = elements.get(op.id)
    if el is None or el["type"] != "wall":
        raise OperationError(f"wall.type: no wall '{op.id}'")
    if op.wall_type is None:
        el.pop("wall_type", None)
    else:
        el |= {"wall_type": op.wall_type, "thickness": type_thickness(op.wall_type)}


def _check_dimensions(eid: str, el: dict[str, Any]) -> None:
    model = CREATE[el["type"]]
    # name, angle and fire_rating are added later and are not part of a create operation
    data = {k: v for k, v in el.items() if k in model.model_fields}
    try:
        model.model_validate({**data, "id": eid, "op": f"{el['type']}.create"})
    except ValidationError as exc:
        err = exc.errors()[0]
        raise OperationError(
            f"element.set: '{eid}' {err['loc'][0]}: {err['msg']}"
        ) from exc


def _movable(elements: dict[str, Any], op: Any) -> dict[str, Any]:
    el = elements.get(op.id)
    if el is None or el["type"] in ("level", "door", "window"):
        raise OperationError(
            f"{op.op}: '{op.id}' cannot be moved; openings move by offset"
        )
    return el


def _mapped(el: dict[str, Any], to: Callable[[Any], list[float]]) -> dict[str, Any]:
    """The element with every point of it passed through `to`."""

    def point(p: Any) -> list[float]:
        return [round(v, 4) + 0.0 for v in to(p)]  # + 0.0 turns -0.0 into 0.0

    result = {k: point(v) if k in ("start", "end", "at") else v for k, v in el.items()}
    if "points" in el:
        result["points"] = [point(p) for p in el["points"]]
    return result


def _carry(
    elements: dict[str, Any], slab_id: str, to: Callable[[Any], list[float]]
) -> None:
    """A slab's openings go where the slab goes."""
    for key, el in list(elements.items()):
        if el.get("slab") == slab_id:
            elements[key] = _mapped(el, to)


def _add_copy(
    elements: dict[str, Any],
    op: Any,
    result: dict[str, Any],
    to: Callable[[Any], list[float]],
) -> None:
    """Add `result` as op.new_id; a copied wall or slab keeps its openings."""
    if not op.new_id or op.new_id in elements:
        raise OperationError(f"{op.op}: give a new_id that is not used")
    if result["type"] == "grid":
        result["name"] = _free_axis_name(elements, result["name"])
    elements[op.new_id] = result
    hosted = [
        (host, v)
        for v in elements.values()
        for host in ("wall", "slab")
        if v.get(host) == op.id
    ]
    numbers = itertools.count()
    for host, opening in hosted:
        name = op.new_id
        while name in elements:
            suffix = f"_o{next(numbers)}"
            name = op.new_id[: 64 - len(suffix)] + suffix  # ids stop at 64 characters
        elements[name] = {**_mapped(opening, to), host: op.new_id}


def _letters(number: int) -> str:
    """1 is A, 26 is Z, 27 is AA."""
    text = ""
    while number:
        number, rest = divmod(number - 1, 26)
        text = chr(65 + rest) + text
    return text


def _free_axis_name(elements: dict[str, Any], old: str) -> str:
    """The first unused number for a numbered axis, else the first unused letters."""
    used = {e.get("name") for e in elements.values() if e["type"] == "grid"}
    names = (str(n) if old.isdigit() else _letters(n) for n in itertools.count(1))
    return next(name for name in names if name not in used)


def _shift(elements: dict[str, Any], op: Shift) -> None:
    """Move or copy one element as it is; joined walls are not stretched (wall.move does that)."""
    el = _movable(elements, op)

    def to(p: Any) -> list[float]:
        return [p[0] + op.dx, p[1] + op.dy]

    result = _mapped(el, to)
    if op.op == "element.move":
        elements[op.id] = result
        _carry(elements, op.id, to)
    else:
        _add_copy(elements, op, result, to)


def _rotate(elements: dict[str, Any], op: Rotate) -> None:
    el = _movable(elements, op)
    a = math.radians(op.angle)
    c, s, (cx, cy) = math.cos(a), math.sin(a), op.centre

    def to(p: Any) -> list[float]:
        x, y = p[0] - cx, p[1] - cy
        return [cx + x * c - y * s, cy + x * s + y * c]

    result = _mapped(el, to)
    if el["type"] == "column":
        result["angle"] = round((el.get("angle", 0) + op.angle) % 360, 4)
    elements[op.id] = result
    _carry(elements, op.id, to)


def _mirror(elements: dict[str, Any], op: Mirror) -> None:
    el = _movable(elements, op)
    (ax, ay), (bx, by) = op.axis
    length = math.dist(*op.axis)
    if length < TOL:
        raise OperationError("element.mirror: the two axis points are the same")
    ux, uy = (bx - ax) / length, (by - ay) / length

    def to(p: Any) -> list[float]:
        along = (p[0] - ax) * ux + (p[1] - ay) * uy
        return [2 * (ax + along * ux) - p[0], 2 * (ay + along * uy) - p[1]]

    result = _mapped(el, to)
    if el["type"] == "column":
        turned = 2 * math.degrees(math.atan2(uy, ux)) - el.get("angle", 0)
        result["angle"] = round(turned % 360, 4)
    target = op.id
    if op.new_id:
        _add_copy(elements, op, result, to)
        target = op.new_id
    else:
        elements[op.id] = result
        _carry(elements, op.id, to)
    if el["type"] == "wall":
        # swap the ends so the wall's left side (where doors swing) is mirrored too;
        # offsets are then measured from the other end.
        # shortcut: the hinge moves to the other jamb; add a door handing field when it matters
        result["start"], result["end"] = result["end"], result["start"]
        total = math.dist(result["start"], result["end"])
        for key, v in list(elements.items()):
            if v.get("wall") == target:
                offset = round(total - v["offset"] - v["width"], 4)
                elements[key] = {**v, "offset": offset}


def _next_axis_name(elements: dict[str, Any], name: str) -> str:
    used = {e.get("name") for e in elements.values() if e["type"] == "grid"}
    if name.isascii() and name.isdigit():
        number = int(name) + 1
        while str(number) in used:
            number += 1
        return str(number)
    if len(name) == 1 and "A" <= name < "Z":
        for code in range(ord(name) + 1, ord("Z") + 1):
            if chr(code) not in used:
                return chr(code)
    raise OperationError(f"element.offset: give a name for the axis next to '{name}'")


def _offset(elements: dict[str, Any], op: Offset) -> None:
    el = elements.get(op.id)
    if el is None or el["type"] not in ("wall", "beam", "grid"):
        raise OperationError(f"element.offset: '{op.id}' is not a wall, beam or axis")
    if op.new_id in elements:
        raise OperationError(f"element.offset: id '{op.new_id}' is already used")
    if abs(op.distance) < TOL:
        raise OperationError("element.offset: the distance is zero")
    (ax, ay), (bx, by) = el["start"], el["end"]
    scale = op.distance / math.dist(el["start"], el["end"])
    result = _mapped(el, lambda p: [p[0] - (by - ay) * scale, p[1] + (bx - ax) * scale])
    if el["type"] == "grid":
        result["name"] = op.name or _next_axis_name(elements, el["name"])
    elements[op.new_id] = result


def _corner(elements: dict[str, Any], op: Corner) -> None:
    walls = [elements.get(op.id), elements.get(op.other)]
    if (
        op.id == op.other
        or any(w is None or w["type"] != "wall" for w in walls)
        or walls[0]["level"] != walls[1]["level"]
    ):
        raise OperationError("wall.corner: give two different walls on one level")
    (a, b), (c, d) = ((w["start"], w["end"]) for w in walls)
    ux, uy, vx, vy = b[0] - a[0], b[1] - a[1], d[0] - c[0], d[1] - c[1]
    cross = ux * vy - uy * vx
    if abs(cross) < 1e-6 * math.hypot(ux, uy) * math.hypot(vx, vy):
        raise OperationError("wall.corner: parallel walls never meet")
    t = ((c[0] - a[0]) * vy - (c[1] - a[1]) * vx) / cross
    meet = [a[0] + t * ux, a[1] + t * uy]
    for wall_id, wall in zip((op.id, op.other), walls, strict=True):
        # shortcut: the end nearer the corner moves, so the longer part of a crossing wall
        # stays; take a picked side when someone needs the shorter one
        end = min(("start", "end"), key=lambda k: math.dist(wall[k], meet))
        old_start = wall["start"]
        moved = _mapped({end: wall[end]}, lambda _: meet)
        elements[wall_id] = {**wall, **moved}
        if end == "start":
            _keep_openings(elements, wall_id, old_start, elements[wall_id])


def _check_slab_openings(elements: dict[str, Any]) -> None:
    cut: dict[str, list[tuple[shapely.Polygon, str]]] = {}
    for eid, el in elements.items():
        if el["type"] != "opening":
            continue
        slab = elements.get(el["slab"])
        if slab is None or slab["type"] not in ("slab", "roof"):
            raise OperationError(f"'{eid}': host slab '{el['slab']}' does not exist")
        outline, host = shapely.Polygon(el["points"]), shapely.Polygon(slab["points"])
        if not host.buffer(TOL).covers(outline) or outline.area > host.area - 0.01:
            raise OperationError(f"'{eid}': must lie inside slab '{el['slab']}'")
        for other, name in cut.setdefault(el["slab"], []):
            if outline.intersection(other).area > TOL:
                raise OperationError(f"'{eid}' overlaps '{name}' in the same slab")
        cut[el["slab"]].append((outline, eid))


def _top_level(elements: dict[str, Any]) -> str | None:
    # Levels stack in creation order, as in the IFC export.
    return next(
        (eid for eid in reversed(elements) if elements[eid]["type"] == "level"), None
    )


def _top_level_stairs(elements: dict[str, Any]) -> set[str]:
    top = _top_level(elements)
    return {
        eid
        for eid, el in elements.items()
        if el["type"] == "stair" and el["level"] == top
    }


def _check(elements: dict[str, Any], saved_stuck: set[str]) -> None:
    """Whole-model rules, so a later move or delete cannot leave a broken reference behind."""
    if len(elements) > MAX_ELEMENTS:
        raise OperationError(f"more than {MAX_ELEMENTS} elements")
    top_level = _top_level(elements)
    for eid, el in elements.items():
        points = [el[k] for k in ("start", "end", "at") if k in el]
        if any(abs(v) > MAX_COORD for p in (*points, *el.get("points", ())) for v in p):
            raise OperationError(f"'{eid}': would leave the {MAX_COORD} m model area")
        if "level" in el and elements.get(el["level"], {}).get("type") != "level":
            raise OperationError(f"'{eid}': level '{el['level']}' does not exist")
        if "points" in el:
            shape = shapely.Polygon(el["points"])
            if not shape.is_valid or shape.area < 0.01:
                raise OperationError(f"'{eid}': outline is flat or crosses itself")
    _check_slab_openings(elements)
    openings: dict[str, list[tuple[float, float, str]]] = {}
    for eid, el in elements.items():
        if el["type"] == "grid" and math.dist(el["start"], el["end"]) < 0.5:
            raise OperationError(f"'{eid}': axis shorter than 0.5 m")
        if el["type"] in ("wall", "beam") and math.dist(el["start"], el["end"]) < 0.1:
            raise OperationError(f"'{eid}': {el['type']} shorter than 0.1 m")
        if "wall_type" in el:
            fixed = type_thickness(el["wall_type"])
            if abs(el["thickness"] - fixed) > 1e-6:
                raise OperationError(
                    f"'{eid}': thickness is {fixed:g} m, set by wall type "
                    f"'{el['wall_type']}'; change or clear the type instead"
                )
        if el["type"] == "stair":
            level = el["level"]
            # Stairs saved before this rule must not block unrelated edits.
            if level == top_level and eid not in saved_stuck:
                raise OperationError(
                    f"'{eid}': stair on level '{level}' needs an existing level above"
                )
            height = elements[level]["height"]
            try:
                stair_steps(height, math.dist(el["start"], el["end"]))
            except OperationError as exc:
                raise OperationError(f"'{eid}': {exc}") from exc
        low, high = WIDTHS.get(el["type"], (0, math.inf))
        if not low <= el.get("width", low) <= high:
            raise OperationError(f"'{eid}': width must be {low} to {high} m")
        if el["type"] in ("door", "window"):
            wall = elements.get(el["wall"])
            if wall is None or wall["type"] != "wall":
                raise OperationError(
                    f"'{eid}': host wall '{el['wall']}' does not exist"
                )
            end = el["offset"] + el["width"]
            if el["offset"] < -TOL:
                raise OperationError(
                    f"'{eid}': would fall off the start of wall '{el['wall']}'"
                )
            if end > math.dist(wall["start"], wall["end"]) + TOL:
                raise OperationError(
                    f"'{eid}': does not fit in wall '{el['wall']}' (ends at {end:g} m)"
                )
            limit = wall.get("height", elements[wall["level"]]["height"])
            if el["height"] + el.get("sill", 0) > limit + TOL:
                raise OperationError(f"'{eid}': taller than wall '{el['wall']}'")
            openings.setdefault(el["wall"], []).append((el["offset"], end, eid))
    for spans in openings.values():
        spans.sort()
        for (_, end, first), (start, _, second) in itertools.pairwise(spans):
            if start < end - TOL:
                raise OperationError(f"'{second}' overlaps '{first}' in the same wall")


def diff(old: dict[str, Any], new: dict[str, Any]) -> dict[str, list[str]]:
    a, b = old["elements"], new["elements"]
    changed = {k for k in a.keys() & b.keys() if a[k] != b[k]}

    # level order sets elevation, so a level that changed place must show on the review card
    def levels(elements: dict[str, Any], other: dict[str, Any]) -> list[str]:
        return [k for k, v in elements.items() if v["type"] == "level" and k in other]

    for before, after in zip(levels(a, b), levels(b, a), strict=True):
        if before != after:
            changed |= {before, after}
    return {
        "added": sorted(b.keys() - a.keys()),
        "changed": sorted(changed),
        "removed": sorted(a.keys() - b.keys()),
    }
