import json

import pytest
from fakes import use, wait

from app import api_agent, providers
from app.runner import AgentRun, Connection
from app.store import Store

KEY = "sk-secret-123456"


def claude_delta(text):
    delta = {"type": "text_delta", "text": text}
    event = {"type": "content_block_delta", "index": 0, "delta": delta}
    return json.dumps({"type": "stream_event", "event": event})


def test_delta_of():
    assert providers.delta_of(claude_delta("Hi")) == "Hi"
    assert providers.delta_of('{"type": "delta", "text": "Hi"}') == "Hi"
    assert providers.parse(claude_delta("Hi")) == []
    assert providers.delta_of("Reading prompt") == ""


def test_partial_reply_is_shown_masked_and_not_saved(tmp_path, monkeypatch):
    store = Store(tmp_path)
    pid = store.create_project("H")
    # the key is split across two deltas, and the run waits before the whole reply
    first, second = claude_delta(f"key {KEY[:6]}"), claude_delta(f"{KEY[6:]} ok")
    whole = {"content": [{"type": "text", "text": f"key {KEY} ok"}]}
    script = f"""
import sys, time, pathlib
data = pathlib.Path(sys.argv[2])
def step(line, name):
    print(line, flush=True)
    while not (data / name).exists():
        time.sleep(0.01)
step({first!r}, "one")
step({second!r}, "two")
print({json.dumps({"type": "assistant", "message": whole})!r}, flush=True)
"""
    use(monkeypatch, tmp_path, script)
    run = AgentRun(tmp_path)
    using = Connection(
        provider="api", model="m", base_url="http://localhost/v1", api_key=KEY
    )
    run.start(pid, "hello", using)

    def reaches(text):
        for _ in range(3000):
            last = run.state()["lines"][-1]
            if last["text"] == text and last.get("partial"):
                return True
            run.reader.join(0.01)
        return False

    assert reaches("key "), run.state()["lines"]  # half a key is held back
    assert len(run.lines) == 1  # only what the human typed is stored
    (tmp_path / "one").touch()
    assert reaches("key [API key] ok"), run.state()["lines"]
    (tmp_path / "two").touch()
    wait(run)
    lines = run.state()["lines"]
    assert [x["text"] for x in lines if x["kind"] == "agent"] == ["key [API key] ok"]
    assert not any(x.get("partial") for x in lines)


def sse(*chunks, done=True):
    lines = [f"data: {json.dumps(c)}\n".encode() for c in chunks]
    return [*lines, b"\n", b"data: [DONE]\n"] if done else lines


def part(**delta):
    return {"choices": [{"delta": delta}]}


def test_api_stream_is_assembled(capsys):
    name = {
        "index": 0,
        "id": "1",
        "function": {"name": "model_query", "arguments": '{"a'},
    }
    rest = {"index": 0, "function": {"arguments": '": 1}'}}
    usage = {"choices": [], "usage": {"prompt_tokens": 3}}
    answer = api_agent.assemble(
        sse(
            part(content="Hel"),
            part(content="lo", tool_calls=[name]),
            part(tool_calls=[rest]),
            usage,
        )
    )
    message = answer["choices"][0]["message"]
    assert message["content"] == "Hello"
    assert message["tool_calls"] == [
        {
            "type": "function",
            "id": "1",
            "function": {"name": "model_query", "arguments": '{"a": 1}'},
        }
    ]
    assert answer["usage"] == {"prompt_tokens": 3}
    said = [json.loads(x) for x in capsys.readouterr().out.splitlines()]
    assert [x["text"] for x in said] == ["Hel", "lo"]


def test_api_stream_cut_off_is_refused():
    with pytest.raises(ValueError, match="cut off"):
        api_agent.assemble(sse(part(content="half"), done=False))
