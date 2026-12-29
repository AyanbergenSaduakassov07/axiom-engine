import sqlite3

from fastapi.testclient import TestClient

from app.main import create_app
from app.store import Store, _sha

LEVEL = [{"op": "level.create", "id": "L1"}]


def sql(store, statement, *args):
    db = sqlite3.connect(store.path)
    with db:
        rows = db.execute(statement, args).fetchall()
    db.close()
    return rows


def approved(store, run_id=None):
    pid = store.create_project("H")
    p = store.propose(pid, 0, LEVEL, "agent", run_id=run_id)
    store.approve(p["id"], p["digest"], "human")
    return pid


def test_edited_event_breaks_the_chain(store):
    pid = approved(store, run_id="run-1")
    events = store.events(pid)
    assert [e["kind"] for e in events] == ["proposed", "applied"]
    assert all(e["at"].endswith("+00:00") for e in events)
    assert [e["data"]["run_id"] for e in events] == ["run-1", "run-1"]
    assert store.verify_events() is None
    for column, value in (("actor", "someone"), ("at", None)):
        old = sql(store, f"SELECT {column} FROM event WHERE seq=2")[0][0]
        sql(store, f"UPDATE event SET {column}=? WHERE seq=2", value)
        assert store.verify_events() == 2
        sql(store, f"UPDATE event SET {column}=? WHERE seq=2", old)
    sql(store, "DELETE FROM event WHERE seq=1")
    assert store.verify_events() == 2


def test_a_stale_proposal_is_logged_once_and_the_applied_one_is_not(store):
    pid = store.create_project("H")
    first = store.propose(pid, 0, LEVEL, "agent")
    other = store.propose(pid, 0, [{"op": "level.create", "id": "L2"}], "agent")
    store.approve(first["id"], first["digest"], "human")
    stale = [e for e in store.events(pid) if e["kind"] == "stale"]
    assert [e["data"]["proposal"] for e in stale] == [other["id"]]
    assert store.verify_events() is None


def test_database_without_timestamps_opens_and_keeps_its_hashes(tmp_path):
    db = sqlite3.connect(tmp_path / "axiom.sqlite")
    with db:
        db.execute(
            "CREATE TABLE event(seq INTEGER PRIMARY KEY, project TEXT NOT NULL,"
            " actor TEXT NOT NULL, kind TEXT NOT NULL, data TEXT NOT NULL,"
            " prev TEXT NOT NULL, hash TEXT NOT NULL)"
        )
        old = _sha("", "p", "human", "applied", "{}")
        db.execute(
            "INSERT INTO event VALUES(1,'p','human','applied','{}','',?)", (old,)
        )
    db.close()
    store = Store(tmp_path)
    pid = approved(store)
    assert store.verify_events() is None
    assert sql(store, "SELECT at, hash FROM event WHERE seq=1") == [(None, old)]
    assert store.events(pid)[0]["at"]
    Store(tmp_path)  # opening again must not add the column twice


def test_events_route_needs_the_token(store):
    pid = approved(store)
    http = TestClient(create_app(store, "secret"))
    url = f"/api/projects/{pid}/events"
    assert http.get(url).status_code == 401
    body = http.get(url, headers={"x-axiom-token": "secret"}).json()
    assert body["broken_at"] is None
    assert len(body["events"]) == 2
