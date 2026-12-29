from fastapi.testclient import TestClient

from app.main import create_app
from app.providers import command
from app.runner import session_of
from app.store import Store


def test_hand_drawing_needs_the_token_and_is_validated(tmp_path):
    store = Store(tmp_path)
    pid = store.create_project("H")
    http = TestClient(create_app(store, "t"))
    url = f"/api/projects/{pid}/edit"
    body = {"base": 0, "operations": [{"op": "level.create", "id": "L1"}]}
    assert http.post(url, json=body).status_code == 401
    head = {"x-axiom-token": "t"}
    assert http.post(url, json=body, headers=head).status_code == 200
    bad = {
        "base": 1,
        "operations": [{"op": "door.create", "id": "d", "wall": "none", "offset": 0}],
    }
    assert http.post(url, json=bad, headers=head).status_code == 409
    assert store.project(pid)["head"] == 1


def test_session_id_is_only_accepted_in_uuid_form():
    assert session_of('{"session_id": "--dangerous"}') == ""
    assert session_of('{"session_id": "0a1b2c3d-0a1b-2c3d-4e5f-0a1b2c3d4e5f"}')


def test_agent_does_not_load_the_users_own_instructions(tmp_path):
    cmd = command("claude", "sonnet", tmp_path)
    assert cmd[cmd.index("--setting-sources") + 1] == ""
    assert cmd[cmd.index("--tools") + 1] == ""
