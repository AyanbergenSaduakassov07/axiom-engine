import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.store import Refused


def wall(eid, y):
    return {
        "op": "wall.create",
        "id": eid,
        "level": "L1",
        "start": [0, y],
        "end": [6, y],
    }


def door(eid, host, offset=1):
    return {"op": "door.create", "id": eid, "wall": host, "offset": offset}


def approve(store, p):
    return store.approve(p["id"], p["digest"], "human")


def two_walls(store):
    pid = store.create_project("H")
    ops = [{"op": "level.create", "id": "L1"}, wall("w1", 0), wall("w2", 4)]
    approve(store, store.propose(pid, 0, ops, "agent"))
    return pid


def test_only_disjoint_proposals_rebase(store):
    pid = two_walls(store)
    a = store.propose(pid, 1, [door("d1", "w1")], "agent")
    window = [{"op": "window.create", "id": "n1", "wall": "w2", "offset": 1}]
    b = store.propose(pid, 1, window, "agent", "a window", run_id="run-7")
    with pytest.raises(Refused, match="only a stale"):
        store.rebase(b["id"], "human")
    approve(store, a)

    new = store.rebase(b["id"], "human")
    assert new["id"] != b["id"] and new["digest"] != b["digest"]
    assert (new["state"], new["base"]) == ("AWAITING_APPROVAL", 2)
    assert (new["author"], new["run_id"], new["note"]) == ("agent", "run-7", "a window")
    assert store.project(pid)["head"] == 2  # nothing applied without a human
    with pytest.raises(Refused, match="STALE"):
        approve(store, b)
    approve(store, new)
    assert {"d1", "n1"} <= store.project(pid)["model"]["elements"].keys()
    assert store.verify_events() is None

    move = store.propose(
        pid, 3, [{"op": "wall.move", "id": "w1", "dx": 0, "dy": 1}], "a"
    )
    late = store.propose(pid, 3, [door("d2", "w1", 3)], "a")
    approve(store, move)
    with pytest.raises(Refused, match="w1"):
        store.rebase(late["id"], "human")


@pytest.mark.parametrize(
    ("first", "second"),
    [
        # the same new id
        ([door("d1", "w1")], [door("d1", "w2")]),
        # a copy would now carry a door that was not reviewed
        (
            [door("d1", "w1")],
            [{"op": "element.copy", "id": "w1", "new_id": "w3", "dx": 0, "dy": 2}],
        ),
        # a corner that joined after review would be dragged along
        (
            [
                {
                    "op": "wall.create",
                    "id": "s",
                    "level": "L1",
                    "start": [0, 0],
                    "end": [0, 2],
                }
            ],
            [{"op": "wall.move", "id": "w1", "dx": 0, "dy": -1}],
        ),
        # the host wall is gone
        ([{"op": "element.delete", "id": "w2"}], [door("d1", "w2")]),
        # the new level would land higher than the one reviewed
        ([{"op": "level.create", "id": "L2"}], [{"op": "level.create", "id": "L3"}]),
    ],
)
def test_doubtful_proposals_stay_stale(store, first, second):
    pid = two_walls(store)
    a = store.propose(pid, 1, first, "a")
    b = store.propose(pid, 1, second, "a")
    approve(store, a)
    with pytest.raises(Refused, match="STALE"):
        store.rebase(b["id"], "human")
    assert len(store.project(pid)["proposals"]) == 3


def test_altered_proposal_does_not_rebase(store):
    pid = two_walls(store)
    a = store.propose(pid, 1, [door("d1", "w1")], "a")
    b = store.propose(pid, 1, [door("d2", "w2")], "a")
    approve(store, a)
    db = sqlite3.connect(store.path)
    with db:
        db.execute(
            "UPDATE proposal SET operations=replace(operations,'d2','d3') WHERE id=?",
            (b["id"],),
        )
    db.close()
    with pytest.raises(Refused, match="altered"):
        store.rebase(b["id"], "human")


def test_rebase_route_needs_the_token(store):
    pid = two_walls(store)
    a = store.propose(pid, 1, [door("d1", "w1")], "a")
    b = store.propose(pid, 1, [door("d2", "w2")], "a")
    approve(store, a)
    http = TestClient(create_app(store, "secret"))
    url = f"/api/proposals/{b['id']}/rebase"
    assert http.post(url).status_code == 401
    made = http.post(url, headers={"x-axiom-token": "secret"})
    assert made.json()["state"] == "AWAITING_APPROVAL"
