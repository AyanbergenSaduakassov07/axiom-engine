import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from app.runner import AgentRun, Connection
from app.store import Store


@pytest.mark.parametrize("sse", [False, True])
def test_api_agent_proposes_through_the_axiom_tools_and_keeps_the_key_private(
    tmp_path, sse
):
    store = Store(tmp_path)
    pid = store.create_project("H")
    seen = []
    arguments = {
        "project_id": pid,
        "base": 0,
        "operations": [{"op": "level.create", "id": "L1"}],
        "note": "level",
    }
    call = {
        "id": "1",
        "function": {"name": "propose_change", "arguments": json.dumps(arguments)},
    }
    replies = [{"tool_calls": [call]}, {"content": "Proposed."}]

    class Fake(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            seen.append(self.headers["Authorization"])
            message = {"role": "assistant", **replies.pop(0)}
            choice = {"delta" if sse else "message": message, "finish_reason": "stop"}
            body = json.dumps({"choices": [choice]})
            self.send_response(200)
            if sse:
                self.send_header("Content-Type", "text/event-stream")
                body = f"data: {body}\n\ndata: [DONE]\n\n"
            self.end_headers()
            self.wfile.write(body.encode())

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    run = AgentRun(tmp_path)
    url = f"http://127.0.0.1:{server.server_port}/v1"
    run.start(
        pid,
        "add a level",
        Connection(provider="api", model="m", base_url=url, api_key="k"),
    )
    end = time.time() + 30
    while time.time() < end and not any(
        x["kind"] in ("done", "error") for x in run.lines
    ):
        time.sleep(0.2)
    server.shutdown()

    assert seen == ["Bearer k", "Bearer k"], run.lines
    assert [p["state"] for p in store.project(pid)["proposals"]] == [
        "AWAITING_APPROVAL"
    ]
    assert store.project(pid)["head"] == 0
    assert "Bearer" not in json.dumps(run.state()) and '"k"' not in json.dumps(
        run.state()
    )
