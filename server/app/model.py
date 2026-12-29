"""The building as typed elements, and the only operations that may change it.

A revision is this document; IFC is generated from it (ifc.py). Element ids are chosen by the
caller, so later operations and other agents can refer to an element before it is applied.
"""

import copy
import itertools
import math
from typing import Annotated, Any, Literal

import shapely
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

TOL = 0.001
MAX_OPERATIONS = 500
MAX_ELEMENTS = 5000

Id = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")]
Coord = Annotated[float, Field(ge=-300, le=300, allow_inf_nan=False)]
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
}


class ElementSet(Op):
    op: Literal["element.set"]
    id: Id
    thickness: float | None = Field(None, ge=0.05, le=1.5)
    height: float | None = Field(None, ge=0.3, le=12)
    width: float | None = Field(None, ge=0.3, le=6)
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
    | SlabCreate
    | DoorCreate
    | WindowCreate
    | SpaceCreate
    | ColumnCreate
    | GridCreate
    | Shift
    | PropertySet
    | ElementSet
    | Delete,
    Field(discriminator="op"),
]
_OPERATIONS = TypeAdapter(list[Operation])


def empty() -> dict[str, Any]:
    return {"elements": {}}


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
        if el.get("level") != wall["level"]:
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
        elif isinstance(op, Shift):
            _shift(elements, op)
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
            elements[op.id] = {**el, **values}
        elif isinstance(op, PropertySet):
            el = elements.get(op.id)
            if el is None or (op.name == "fire_rating" and el["type"] != "door"):
                raise OperationError(f"property.set: '{op.id}' cannot take {op.name}")
            el[op.name] = op.value
        else:
            if op.id in elements:
                raise OperationError(f"{op.op}: id '{op.id}' is already used")
            data = op.model_dump(mode="json", exclude={"op", "id"}, exclude_none=True)
            elements[op.id] = {"type": op.op.split(".")[0], **data}
    _check(elements)
    return {"elements": elements}


def _shift(elements: dict[str, Any], op: Shift) -> None:
    """Move or copy one element as it is; joined walls are not stretched (wall.move does that)."""
    el = elements.get(op.id)
    if el is None or el["type"] in ("level", "door", "window"):
        raise OperationError(
            f"{op.op}: '{op.id}' cannot be moved; openings move by offset"
        )

    def moved(point: list[float]) -> list[float]:
        return [round(point[0] + op.dx, 4), round(point[1] + op.dy, 4)]

    result = {k: moved(v) if k in ("start", "end", "at") else v for k, v in el.items()}
    if "points" in el:
        result["points"] = [moved(p) for p in el["points"]]
    if op.op == "element.move":
        elements[op.id] = result
        return
    if not op.new_id or op.new_id in elements:
        raise OperationError("element.copy: give a new_id that is not used")
    elements[op.new_id] = result
    # a copied wall keeps its doors and windows
    hosted = [(k, v) for k, v in elements.items() if v.get("wall") == op.id]
    for index, (_, opening) in enumerate(hosted):
        name = f"{op.new_id}_o{index}"
        if name in elements:
            raise OperationError(f"element.copy: id '{name}' is already used")
        elements[name] = {**opening, "wall": op.new_id}


def _check(elements: dict[str, Any]) -> None:
    """Whole-model rules, so a later move or delete cannot leave a broken reference behind."""
    if len(elements) > MAX_ELEMENTS:
        raise OperationError(f"more than {MAX_ELEMENTS} elements")
    for eid, el in elements.items():
        if "level" in el and elements.get(el["level"], {}).get("type") != "level":
            raise OperationError(f"'{eid}': level '{el['level']}' does not exist")
        if "points" in el:
            shape = shapely.Polygon(el["points"])
            if not shape.is_valid or shape.area < 0.01:
                raise OperationError(f"'{eid}': outline is flat or crosses itself")
    openings: dict[str, list[tuple[float, float, str]]] = {}
    for eid, el in elements.items():
        if el["type"] == "grid" and math.dist(el["start"], el["end"]) < 0.5:
            raise OperationError(f"'{eid}': axis shorter than 0.5 m")
        if el["type"] == "wall" and math.dist(el["start"], el["end"]) < 0.1:
            raise OperationError(f"'{eid}': wall shorter than 0.1 m")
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
