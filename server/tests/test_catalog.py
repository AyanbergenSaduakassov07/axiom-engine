import json

import pytest

from app.model import apply
from app.providers import command, info_of, validate


def test_effort_and_model_reach_each_agent(tmp_path):
    claude = command("claude", "opus", tmp_path, effort="xhigh")
    assert claude[claude.index("--effort") + 1] == "xhigh"
    codex = command("codex", "gpt-x", tmp_path, effort="high")
    assert codex[codex.index("-m") + 1] == "gpt-x"
    with pytest.raises(ValueError):
        validate("claude", "opus", "", "turbo")


def test_run_info_is_read_from_claude_lines():
    assert info_of(json.dumps({"type": "system", "subtype": "init", "model": "m"})) == {
        "model": "m"
    }
    usage = {"input_tokens": 1, "cache_read_input_tokens": 2, "output_tokens": 3}
    line = {"type": "assistant", "message": {"usage": usage}}
    assert info_of(json.dumps(line)) == {"context_used": 6}
    assert info_of("noise") == {}


def test_dimensions_can_be_edited_only_where_they_exist():
    wall = {
        "op": "wall.create",
        "id": "w",
        "level": "L1",
        "start": [0, 0],
        "end": [4, 0],
    }
    doc = apply({"elements": {}}, [{"op": "level.create", "id": "L1"}, wall])
    edited = apply(doc, [{"op": "element.set", "id": "w", "thickness": 0.38}])
    assert edited["elements"]["w"]["thickness"] == 0.38
    with pytest.raises(ValueError):
        apply(doc, [{"op": "element.set", "id": "w", "sill": 1.0}])
