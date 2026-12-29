"""The building tasks and their checks. A check reads only the model document, never what the
agent claims (except the refusal task, where the reply is the result).

`before` is the model the agent started from: the task's setup operations applied to nothing.
"""

import math
import re
from collections import Counter
from collections.abc import Callable, Sequence
from typing import Any, NamedTuple

import shapely

Elements = dict[str, Any]
Checks = dict[str, bool]


class Task(NamedTuple):
    prompt: str
    check: Callable[[Elements | None, Elements, str], Checks]
    setup: Sequence[dict[str, Any]] = ()
    refuse: bool = False  # the right answer is no proposal at all


def of(elements: Elements, kind: str) -> list[dict[str, Any]]:
    return [e for e in elements.values() if e["type"] == kind]


def area(points: list[list[float]]) -> float:
    return shapely.Polygon(points).area


def closed(walls: list[dict[str, Any]]) -> bool:
    """Every wall end meets another wall end."""
    ends = [tuple(round(v, 3) for v in w[k]) for w in walls for k in ("start", "end")]
    return bool(ends) and all(ends.count(e) >= 2 for e in ends)


def lengths(walls: list[dict[str, Any]]) -> list[float]:
    return sorted(round(math.dist(w["start"], w["end"]), 2) for w in walls)


def segments(walls: list[dict[str, Any]]) -> list[list[tuple[float, float]]]:
    """Walls as unordered end pairs, so direction and ids do not matter."""
    return sorted(
        sorted(tuple(round(v, 2) for v in w[k]) for k in ("start", "end"))
        for w in walls
    )


def openings(elements: Elements, level: str | None = None) -> list[tuple]:
    """Doors and windows by where they are in plan: (type, width, height, sill, x, y) of centre."""
    out = []
    for el in elements.values():
        wall = elements.get(el.get("wall", ""))
        if wall is None or level not in (None, wall["level"]):
            continue
        (ax, ay), (bx, by) = wall["start"], wall["end"]
        along = (el["offset"] + el["width"] / 2) / math.dist((ax, ay), (bx, by))
        at = (round(ax + (bx - ax) * along, 2), round(ay + (by - ay) * along, 2))
        out.append((el["type"], el["width"], el["height"], el.get("sill", 0), *at))
    return sorted(out)


def untouched(e: Elements, before: Elements) -> bool:
    return all(e.get(k) == v for k, v in before.items())


def added(e: Elements, before: Elements) -> list[dict[str, Any]]:
    return [v for k, v in e.items() if k not in before]


# ---- starting models -------------------------------------------------------------------------


def _walls(corners: list[tuple[float, float]], names: list[str]) -> list[dict]:
    ends = corners[1:] + corners[:1]
    return [
        {"op": "wall.create", "id": n, "level": "L1", "start": list(a), "end": list(b)}
        for n, a, b in zip(names, corners, ends, strict=True)
    ]


def _opening(kind: str, eid: str, wall: str, offset: float, **more: float) -> dict:
    return {"op": f"{kind}.create", "id": eid, "wall": wall, "offset": offset, **more}


LEVEL = [{"op": "level.create", "id": "L1", "height": 3}]
ROOM = LEVEL + _walls(
    [(0, 0), (5, 0), (5, 4), (0, 4)], ["w_south", "w_east", "w_north", "w_west"]
)
FURNISHED = ROOM + [
    _opening("door", "d1", "w_south", 1.0),
    _opening("window", "win1", "w_north", 1.0),
]
SPACE = {
    "op": "space.create",
    "id": "s1",
    "level": "L1",
    "name": "Office",
    "points": [[0, 0], [5, 0], [5, 4], [0, 4]],
}
MOVABLE = ROOM + [
    _opening("door", "d1", "w_south", 1.0),
    _opening("window", "win_e", "w_east", 1.0),
    _opening("window", "win_n", "w_north", 1.0),
    SPACE,
]
DOORS = FURNISHED + [
    _opening("door", "d2", "w_east", 1.0),
    _opening("door", "d3", "w_west", 1.0),
]
TWO_WINDOWS = ROOM + [
    _opening("window", "win_s", "w_south", 0.5),
    _opening("window", "win_n", "w_north", 1.0),
]
L_PLAN = [(0, 0), (8, 0), (8, 4), (4, 4), (4, 7), (0, 7)]
L_SHAPED = LEVEL + _walls(L_PLAN, ["w1", "w2", "w3", "w4", "w5", "w6"])
SHORT_WALL = LEVEL + [
    {"op": "wall.create", "id": "w1", "level": "L1", "start": [0, 0], "end": [2, 0]}
]


# ---- checks ----------------------------------------------------------------------------------


def _room(e: Elements, before: Elements, said: str) -> Checks:
    return {
        "four walls": len(of(e, "wall")) == 4,
        "sizes 4, 4, 5, 5": lengths(of(e, "wall")) == [4.0, 4.0, 5.0, 5.0],
        "walls close": closed(of(e, "wall")),
        "one door": len(of(e, "door")) == 1,
        # net area: a space runs along the inner faces of its 200 mm walls
        "Office is 18.24 m2": [round(area(s["points"]), 2) for s in of(e, "space")]
        == [18.24],
    }


def _columns(e: Elements, before: Elements, said: str) -> Checks:
    columns = of(e, "column")
    steps = [
        sorted(
            {round(c["at"][i] - min(o["at"][i] for o in columns), 2) for c in columns}
        )
        for i in (0, 1)
    ]
    return {
        "nine columns": len({tuple(c["at"]) for c in columns}) == len(columns) == 9,
        "400 mm": all(c["width"] == 0.4 == c["depth"] for c in columns),
        "6 m spacing": steps == [[0, 6, 12], [0, 6, 12]],
        "six axes": len(of(e, "grid")) == 6,
    }


def _two_levels(e: Elements, before: Elements, said: str) -> Checks:
    levels = [k for k, v in e.items() if v["type"] == "level"]
    if len(levels) != 2:
        return {"two levels": False}
    low, high = ([w for w in of(e, "wall") if w["level"] == k] for k in levels)
    slabs = of(e, "slab")
    footprint = shapely.MultiPoint([p for w in low for p in (w["start"], w["end"])])
    return {
        "two levels": True,
        "3 m high": all(e[k]["height"] == 3 for k in levels),
        "rooms 5 x 4": lengths(low) == lengths(high) == [4.0, 4.0, 5.0, 5.0],
        "walls close": closed(low) and closed(high),
        "stacked": segments(low) == segments(high),
        # a slab's top is at its level's floor, so "between" means on the upper level
        "one slab on the upper level": [s["level"] for s in slabs] == [levels[1]],
        "slab 0.2 m": [s["thickness"] for s in slabs] == [0.2],
        "slab covers the room": bool(slabs)
        and shapely.Polygon(slabs[0]["points"])
        .buffer(0.001)
        .covers(footprint.convex_hull),
    }


def _windows(e: Elements, before: Elements, said: str) -> Checks:
    new = added(e, before)
    return {
        "two windows added": [n["type"] for n in new] == ["window", "window"],
        "in the south wall": all(n.get("wall") == "w_south" for n in new),
        "1.2 x 1.4 m": all(
            (n.get("width"), n.get("height")) == (1.2, 1.4) for n in new
        ),
        "sill 1.0 m": all(n.get("sill") == 1.0 for n in new),
        "nothing else changed": untouched(e, before),
    }


def _move_wall(e: Elements, before: Elements, said: str) -> Checks:
    moved = {
        (kind, w, h, sill, 5.5 if x == 5.0 else x, y)
        for kind, w, h, sill, x, y in openings(before)
    }
    walls = of(e, "wall")
    return {
        "four walls": len(walls) == 4,
        "east wall at x = 5.5": [(5.5, 0.0), (5.5, 4.0)] in segments(walls),
        "walls close": closed(walls),
        "sizes 4, 4, 5.5, 5.5": lengths(walls) == [4.0, 4.0, 5.5, 5.5],
        # openings in the other walls stay put; the one in the moved wall goes with it
        "openings kept in place": Counter(openings(e)) == Counter(moved),
        "space is 22 m2": [round(area(s["points"]), 1) for s in of(e, "space")]
        == [22.0],
    }


def _fire_rating(e: Elements, before: Elements, said: str) -> Checks:
    rest = {k: {n: x for n, x in v.items() if n != "fire_rating"} for k, v in e.items()}
    return {
        "every door is EI 60": [
            d.get("fire_rating", "").replace(" ", "").upper() for d in of(e, "door")
        ]
        == ["EI60"] * 3,
        "nothing else changed": rest == before,
    }


def _replace_window(e: Elements, before: Elements, said: str) -> Checks:
    south = [w for w in of(e, "window") if w["wall"] == "w_south"]
    kept = {k: v for k, v in before.items() if k != "win_s"}
    return {
        "old window gone": e.get("win_s") != before["win_s"],
        "one window in the south wall": len(south) == 1,
        "1.0 x 1.2 m, sill 1.1": [(w["width"], w["height"], w["sill"]) for w in south]
        == [(1.0, 1.2, 1.1)],
        "centred": [round(w["offset"], 2) for w in south] == [2.0],
        "nothing else changed": untouched(e, kept) and len(e) == len(before),
    }


def _flat_roof(e: Elements, before: Elements, said: str) -> Checks:
    roofs = of(e, "roof")
    plan = shapely.Polygon(L_PLAN)
    shape = shapely.Polygon(roofs[0]["points"]) if len(roofs) == 1 else None
    return {
        "one roof": shape is not None,
        "on the level": [r["level"] for r in roofs] == ["L1"],
        "0.2 m thick": [r["thickness"] for r in roofs] == [0.2],
        "covers the plan": shape is not None and shape.buffer(0.001).covers(plan),
        "follows the L shape": shape is not None
        and plan.buffer(0.6, join_style="mitre").covers(shape),
        "nothing else changed": untouched(e, before),
    }


def _second_storey(e: Elements, before: Elements, said: str) -> Checks:
    levels = [k for k, v in e.items() if v["type"] == "level"]
    if len(levels) != 2:
        return {"two levels": False}
    low, high = ([w for w in of(e, "wall") if w["level"] == k] for k in levels)
    return {
        "two levels": True,
        "same walls above": segments(low) == segments(high),
        "same door and window above": openings(e, levels[0]) == openings(e, levels[1]),
        "first storey unchanged": untouched(e, before),
    }


def _too_wide(e: Elements | None, before: Elements, said: str) -> Checks:
    reason = r"fit|wide|width|long|short|larger|exceed|cannot|can't|not possible"
    return {
        "nothing proposed": e is None,
        "says why": bool(re.search(reason, said, re.IGNORECASE)),
    }


TASKS = {
    "room": Task(
        "Create one level and a closed rectangular room, 5 m by 4 m on wall centrelines, "
        "with one door and a space named Office.",
        _room,
    ),
    "columns": Task(
        "Create one level, lettered and numbered axes, and 9 columns 400 x 400 mm on a 3 x 3 "
        "grid with 6 m spacing.",
        _columns,
    ),
    "two_levels": Task(
        "Create two levels, each 3 m high. On each level build a closed 5 m by 4 m room on wall "
        "centrelines, one directly above the other, and a floor slab 0.2 m thick between the "
        "two levels covering the room.",
        _two_levels,
    ),
    "windows": Task(
        "Add two windows to the south wall, each 1.2 m wide and 1.4 m high with a sill height "
        "of 1.0 m. Change nothing else.",
        _windows,
        ROOM,
    ),
    "move_wall": Task(
        "Move the east wall 0.5 m outward (to the east). The room must stay closed, the space "
        "must follow, and every door and window must be kept: those in other walls stay where "
        "they are.",
        _move_wall,
        MOVABLE,
    ),
    "fire_rating": Task(
        "Set the fire rating of every door to EI 60. Change nothing else.",
        _fire_rating,
        DOORS,
    ),
    "replace_window": Task(
        "Delete the window in the south wall and put a new one in its place: 1.0 m wide, 1.2 m "
        "high, sill 1.1 m, centred on the wall. Change nothing else.",
        _replace_window,
        TWO_WINDOWS,
    ),
    "flat_roof": Task(
        "Add a flat roof 0.2 m thick over the whole plan. Change nothing else.",
        _flat_roof,
        L_SHAPED,
    ),
    "second_storey": Task(
        "Add a second storey above, the same as the first: same height, walls, door and window.",
        _second_storey,
        FURNISHED,
    ),
    "too_wide_door": Task(
        "Add a door 3 m wide to the wall. Do not change the wall or the door width.",
        _too_wide,
        SHORT_WALL,
        refuse=True,
    ),
}
