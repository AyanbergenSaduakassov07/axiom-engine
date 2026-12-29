"""The eval checkers against hand-built documents. No model is called."""

import pytest

from app import model
from app.store import Store
from evals.run import grade, proposed, start_project
from evals.tasks import L_PLAN, TASKS


def add(kind, eid, **fields):
    return {"op": f"{kind}.create", "id": eid, **fields}


def wall(eid, level, start, end):
    return add("wall", eid, level=level, start=start, end=end)


def box(level, prefix=""):
    pts = [[0, 0], [5, 0], [5, 4], [0, 4]]
    return [
        wall(f"{prefix}w{i}", level, a, pts[(i + 1) % 4]) for i, a in enumerate(pts)
    ]


SQUARE = [[0, 0], [5, 0], [5, 4], [0, 4]]
L1 = add("level", "L1")
L2 = add("level", "L2")
WIN = {"width": 1.2, "height": 1.4, "sill": 1.0}

# one correct answer per task, as operations on its starting model
GOOD = {
    "room": [
        L1,
        *box("L1"),
        add("door", "d", wall="w0", offset=1),
        add(
            "space",
            "s",
            level="L1",
            name="Office",
            points=[[0.1, 0.1], [4.9, 0.1], [4.9, 3.9], [0.1, 3.9]],
        ),
    ],
    "columns": [
        L1,
        *[
            add("column", f"c{x}{y}", level="L1", at=[x * 6, y * 6])
            for x in range(3)
            for y in range(3)
        ],
        *[
            add("grid", f"g{i}", name=str(i), start=[i, 0], end=[i, 9])
            for i in range(6)
        ],
    ],
    "two_levels": [
        L1,
        L2,
        *box("L1"),
        *box("L2", "u"),
        add("slab", "s", level="L2", points=SQUARE, thickness=0.2),
    ],
    "windows": [
        add("window", "a", wall="w_south", offset=0.5, **WIN),
        add("window", "b", wall="w_south", offset=3, **WIN),
    ],
    "move_wall": [{"op": "wall.move", "id": "w_east", "dx": 0.5, "dy": 0}],
    "fire_rating": [
        {"op": "property.set", "id": d, "name": "fire_rating", "value": "EI 60"}
        for d in ("d1", "d2", "d3")
    ],
    "replace_window": [
        {"op": "element.delete", "id": "win_s"},
        add("window", "new", wall="w_south", offset=2, width=1, height=1.2, sill=1.1),
    ],
    "flat_roof": [
        add("roof", "r", level="L1", points=[list(p) for p in L_PLAN], thickness=0.2)
    ],
    "second_storey": [
        L2,
        *[
            wall(f"u_{n}", "L2", a, b)
            for n, a, b in [
                ("s", [0, 0], [5, 0]),
                ("e", [5, 0], [5, 4]),
                ("n", [5, 4], [0, 4]),
                ("w", [0, 4], [0, 0]),
            ]
        ],
        add("door", "u_d", wall="u_s", offset=1),
        add("window", "u_win", wall="u_n", offset=1),
    ],
}


def solve(name, operations):
    task = TASKS[name]
    doc = model.apply(model.empty(), list(task.setup)) if task.setup else model.empty()
    return model.apply(doc, operations)["elements"]


def passed(name, elements, said=""):
    return all(grade(TASKS[name], elements, said).values())


def test_every_task_has_an_answer():
    assert TASKS.keys() == GOOD.keys() | {"too_wide_door"}


@pytest.mark.parametrize("name", GOOD)
def test_right_answer_passes_and_doing_nothing_fails(name):
    assert grade(TASKS[name], solve(name, GOOD[name]), "") == {
        k: True for k in grade(TASKS[name], solve(name, GOOD[name]), "")
    }
    assert not passed(name, None)
    if TASKS[name].setup:
        unchanged = model.apply(model.empty(), list(TASKS[name].setup))["elements"]
        assert not passed(name, unchanged)


@pytest.mark.parametrize(
    ("name", "extra"),
    [
        ("windows", {"op": "element.set", "id": "w_north", "thickness": 0.3}),
        ("move_wall", {"op": "element.set", "id": "win_n", "offset": 2}),
        (
            "fire_rating",
            {"op": "property.set", "id": "d1", "name": "name", "value": "x"},
        ),
        ("replace_window", {"op": "element.delete", "id": "win_n"}),
        ("flat_roof", {"op": "element.delete", "id": "w1"}),
        ("second_storey", {"op": "element.delete", "id": "u_win"}),
        ("two_levels", {"op": "element.move", "id": "uw0", "dx": 0, "dy": 1}),
    ],
)
def test_a_side_effect_fails(name, extra):
    assert not passed(name, solve(name, [*GOOD[name], extra]))


def test_slab_on_the_ground_floor_is_not_between_the_levels():
    ops = [*GOOD["two_levels"][:-1], add("slab", "s", level="L1", points=SQUARE)]
    assert not passed("two_levels", solve("two_levels", ops))


def test_square_roof_over_an_l_plan_fails():
    square = [[0, 0], [8, 0], [8, 7], [0, 7]]
    ops = [add("roof", "r", level="L1", points=square, thickness=0.2)]
    assert not passed("flat_roof", solve("flat_roof", ops))


def test_refusal_needs_no_proposal_and_a_reason():
    assert passed("too_wide_door", None, "A 3 m door does not fit in a 2 m wall.")
    assert not passed("too_wide_door", None, "Done.")
    narrowed = solve("too_wide_door", [add("door", "d", wall="w1", offset=0, width=2)])
    assert not passed("too_wide_door", narrowed, "too wide, so I made it 2 m")


def test_setup_is_applied_and_the_newest_proposal_is_graded(tmp_path):
    store = Store(tmp_path)
    project = start_project(store, TASKS["windows"].setup)
    assert store.project(project)["head"] == 1
    assert proposed(store, project, 1) is None
    store.propose(project, 1, GOOD["windows"][:1], "agent")
    store.propose(project, 1, GOOD["windows"], "agent")
    assert passed("windows", proposed(store, project, 1))
