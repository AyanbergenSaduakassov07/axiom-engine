import json

from app.providers import usage_of


def test_usage_is_read_from_claude_and_codex_lines():
    claude = {
        "type": "result",
        "total_cost_usd": 0.01,
        "usage": {"input_tokens": 5, "cache_read_input_tokens": 10, "output_tokens": 3},
    }
    assert usage_of(json.dumps(claude)) == {"input": 15, "output": 3, "cost_usd": 0.01}
    codex = {"type": "turn.completed", "usage": {"input_tokens": 7, "output_tokens": 2}}
    assert usage_of(json.dumps(codex))["input"] == 7
    assert usage_of("not json") == {}
