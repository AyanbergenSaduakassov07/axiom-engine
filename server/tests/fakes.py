"""A fake agent for tests: a child process that uses the real MCP server, never a model."""

import sys
import time

from app import providers

PID_OF_TASK = {"title": "Walls", "prompt": "Add walls", "complexity": "small"}

# argv: server folder, data folder, what to do
PROPOSE = """
import asyncio, re, sys
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from fastmcp import Client
from app.mcp_server import create_server
from app.store import Store

async def main():
    order = sys.stdin.read()
    project = re.search(r"Project id: (\\w+)", order).group(1)
    store = Store(Path(sys.argv[2]))
    project_now = store.project(project)
    ops = [{"op": "level.create", "id": "L%d" % len(project_now["proposals"])}]
    async with Client(create_server(store)) as client:
        args = {"project_id": project, "base": project_now["head"], "operations": ops}
        await client.call_tool("propose_change", args)

asyncio.run(main())
"""


def use(monkeypatch, data, script=PROPOSE):
    """Every launch runs `script`; returns the list of calls made to providers.command."""
    calls = []

    def command(*args, **kwargs):
        calls.append(args)
        return [sys.executable, "-c", script, str(providers.SERVER), str(data)]

    monkeypatch.setattr(providers, "command", command)
    monkeypatch.setattr(
        providers, "catalog", lambda: {p: [] for p in ("claude", "codex", "api", "mcp")}
    )
    return calls


def wait(run, seconds=30):
    end = time.time() + seconds
    while time.time() < end:
        if not run.running and not run.reader.is_alive():
            return
        time.sleep(0.01)
    raise AssertionError("the fake agent did not finish")


def plan(run, project_id):
    run.plan = [{**PID_OF_TASK, "discipline": "architecture", "status": "queued"}]
    run.plan_project = project_id
