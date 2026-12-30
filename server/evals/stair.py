"""Stair evaluation tasks and checks. A check reads only the model document, never what the
agent claims (except refusal tasks, where the reply is the result).
"""

import math
import re
from typing import Any

from app.model import WIDTHS, OperationError, stair_steps
from evals.tasks import Checks, Elements, Task, added, untouched

_CORNERS = [(0, 0), (5, 0), (5, 4), (0, 4)]
_SIDES = ["south", "east", "north", "west"]


def _box_walls(level: str, suffix: str = "") -> list[dict[str, Any]]:
    ends = _CORNERS[1:] + _CORNERS[:1]
    return [
        {
            "op": "wall.create",
            "id": f"w_{side}{suffix}",
            "level": level,
            "start": list(a),
            "end": list(b),
        }
        for side, a, b in zip(_SIDES, _CORNERS, ends, strict=True)
    ]


# ---- starting models -------------------------------------------------------------------------

TWO_STOREY = (
    [
        {"op": "level.create", "id": "L1", "height": 3},
        {"op": "level.create", "id": "L2", "height": 3},
    ]
    + _box_walls("L1")
    + _box_walls("L2", "_l2")
)
TWO_STOREY_WITH_SLAB = TWO_STOREY + [
    {
        "op": "slab.create",
        "id": "s_l2",
        "level": "L2",
        "points": [[0, 0], [5, 0], [5, 4], [0, 4]],
        "thickness": 0.2,
    }
]


# ---- checks ----------------------------------------------------------------------------------


def _stair_between_levels(e: Elements | None, before: Elements, said: str) -> Checks:
    if e is None:
        return {"one stair added": False}
    new = added(e, before)
    stairs = [n for n in new if n["type"] == "stair"]
    stair = stairs[0] if len(stairs) == 1 else None
    low, high = WIDTHS["stair"]
    valid_steps = False
    if stair is not None:
        try:
            stair_steps(before["L1"]["height"], math.dist(stair["start"], stair["end"]))
            valid_steps = True
        except OperationError:
            valid_steps = False
    return {
        "one stair added": stair is not None,
        "stair on lower level": stair is not None and stair.get("level") == "L1",
        "width 1.2 m": stair is not None
        and stair.get("width") == 1.2
        and low <= stair["width"] <= high,
        "valid rise and going": valid_steps,
        "slab opening on L2": any(
            n["type"] == "opening" and n.get("slab") == "s_l2" for n in new
        ),
        "nothing else changed": untouched(e, before),
    }


def _top_storey_refused(e: Elements | None, before: Elements, said: str) -> Checks:
    reason = r"level above|upper|top storey|top level|no level|cannot|can't|not possible"
    return {
        "nothing proposed": e is None,
        "says why": bool(re.search(reason, said, re.IGNORECASE)),
    }


def _short_run_refused(e: Elements | None, before: Elements, said: str) -> Checks:
    reason = r"short|run|going|riser|minimum|3\.5|cannot|can't|not possible|fit"
    return {
        "nothing proposed": e is None,
        "says why": bool(re.search(reason, said, re.IGNORECASE)),
    }


STAIR_TASKS: dict[str, Task] = {
    "stair_between_levels": Task(
        "Add a straight stair connecting L1 to L2 (width 1.2 m) and cut a stairwell opening "
        "in the L2 floor slab above it. Change nothing else.",
        _stair_between_levels,
        TWO_STOREY_WITH_SLAB,
    ),
    "stair_on_top_storey_refused": Task(
        "Add a stair on L2 (the top storey). Do not add a level above.",
        _top_storey_refused,
        TWO_STOREY,
        refuse=True,
    ),
    "stair_too_short_run_refused": Task(
        "Add a straight stair on L1 climbing to L2 with a 2 m run. Do not change the level "
        "height or run length.",
        _short_run_refused,
        TWO_STOREY,
        refuse=True,
    ),
}
