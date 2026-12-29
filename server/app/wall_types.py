"""A small catalogue of layered walls.

The values are illustrative: not checked against KZ norms, and no thermal performance is claimed.
Layers run from the wall's right side (looking start to end) to its left, which is outside to
inside for an outline drawn anticlockwise.
"""

from typing import Literal, get_args

WallTypeId = Literal["brick_insulated", "gas_block", "partition"]

WALL_TYPES: dict[str, tuple[str, list[tuple[str, float]]]] = {
    "brick_insulated": (
        "Brick 380 + insulation 100 + render",
        [("Cement render", 0.02), ("Mineral wool", 0.1), ("Ceramic brick", 0.38)],
    ),
    "gas_block": (
        "Gas block 300, rendered and plastered",
        [
            ("Cement render", 0.02),
            ("Aerated concrete block", 0.3),
            ("Gypsum plaster", 0.01),
        ],
    ),
    "partition": (
        "Partition 100, gypsum board on a frame",
        # shortcut: the frame's studs are not counted; add them when a schedule needs steel
        [("Gypsum board", 0.0125), ("Mineral wool", 0.075), ("Gypsum board", 0.0125)],
    ),
}
assert set(WALL_TYPES) == set(get_args(WallTypeId))


def thickness(wall_type: str) -> float:
    return round(sum(t for _, t in WALL_TYPES[wall_type][1]), 4)
