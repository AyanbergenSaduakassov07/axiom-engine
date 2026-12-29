import json

from app.providers import command, parse


def test_agent_gets_only_axiom_tools(tmp_path):
    cmd = command("claude", "sonnet", tmp_path)
    assert cmd[cmd.index("--tools") + 1] == ""
    assert "--strict-mcp-config" in cmd
    allowed = cmd[cmd.index("--allowedTools") + 1].split(",")
    assert all(t.startswith("mcp__axiom__") for t in allowed)


def test_stream_lines_become_readable_entries():
    call = {
        "type": "tool_use",
        "name": "mcp__axiom__propose_change",
        "input": {"operations": [1, 2]},
    }
    raw = json.dumps({"type": "assistant", "message": {"content": [call]}})
    assert parse(raw) == [("tool", "propose_change (2 operations)")]
    assert parse('{"type": "system"}') == []
