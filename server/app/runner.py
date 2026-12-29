"""Run the user's own Claude Code inside the app, limited to Axiom's tools.

The unmodified `claude` binary uses the user's own sign-in; Axiom never reads or forwards it.
One run at a time. Output is kept in memory only.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any

SERVER = Path(__file__).resolve().parents[1]
TOOLS = ("list_projects", "model_query", "propose_change", "proposal_status", "check_proposal")
# curated, so the agent process does not inherit unrelated secrets
ENV = ("PATH", "HOME", "USER", "LOGNAME", "SHELL", "LANG", "LC_ALL", "TERM", "TMPDIR")
MAX_LINES = 400


class AgentRun:
    def __init__(self, data: Path) -> None:
        self.data = data
        self.lines: list[dict[str, str]] = []
        self.process: subprocess.Popen[str] | None = None
        self._lock = threading.Lock()

    @property
    def running(self) -> bool:
        return self.process is not None and self.process.poll() is None

    def state(self) -> dict[str, Any]:
        return {"running": self.running, "available": bool(shutil.which("claude")), "lines": self.lines}

    def command(self) -> list[str]:
        server = {
            "command": sys.executable,
            "args": ["-m", "app.mcp_server"],
            "env": {"AXIOM_DATA_DIR": str(self.data), "PYTHONPATH": str(SERVER)},
        }
        return [
            shutil.which("claude") or "claude", "-p", "--output-format", "stream-json", "--verbose",
            "--mcp-config", json.dumps({"mcpServers": {"axiom": server}}), "--strict-mcp-config",
            "--tools", "", "--permission-mode", "dontAsk",
            "--allowedTools", ",".join(f"mcp__axiom__{t}" for t in TOOLS),
        ]  # fmt: skip

    def start(self, project_id: str, prompt: str) -> None:
        with self._lock:
            if self.running:
                raise ValueError("an agent run is already in progress")
            self.lines = [{"kind": "you", "text": prompt}]
            self.process = subprocess.Popen(
                self.command(),
                cwd=tempfile.mkdtemp(prefix="axiom-agent-"),  # not inside any project or the data folder
                env={k: os.environ[k] for k in ENV if k in os.environ},
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
        self.process.stdin.write(f"Project id: {project_id}. Propose this change:\n{prompt}")
        self.process.stdin.close()
        threading.Thread(target=self._read, args=(self.process,), daemon=True).start()

    def cancel(self) -> None:
        if self.running:
            self.process.terminate()
            self._add("error", "Cancelled.")

    def _add(self, kind: str, text: str) -> None:
        self.lines = [*self.lines, {"kind": kind, "text": text[:2000]}][-MAX_LINES:]

    def _read(self, process: subprocess.Popen[str]) -> None:
        for raw in process.stdout:
            if process is not self.process:
                return
            for kind, text in parse(raw):
                self._add(kind, text)
        if process.wait() != 0:
            self._add("error", f"The agent stopped with code {process.returncode}.")


def parse(raw: str) -> list[tuple[str, str]]:
    """One stream-json line into (kind, text) entries; anything unknown is left out."""
    try:
        event = json.loads(raw)
    except json.JSONDecodeError:
        return [("error", raw.strip())] if raw.strip() else []
    out: list[tuple[str, str]] = []
    if event.get("type") == "assistant":
        for block in event.get("message", {}).get("content", []):
            if block.get("type") == "text":
                out.append(("agent", block["text"].replace("**", "")))
            elif block.get("type") == "tool_use":
                count = len(block.get("input", {}).get("operations", []))
                name = block.get("name", "tool").removeprefix("mcp__axiom__")
                out.append(("tool", f"{name} ({count} operations)" if count else name))
    elif event.get("type") == "user":
        content = event.get("message", {}).get("content", [])
        for block in content if isinstance(content, list) else []:
            if block.get("is_error"):
                out.append(("error", json.dumps(block.get("content"))))
    elif event.get("type") == "result":
        seconds = event.get("duration_ms", 0) / 1000
        usage = event.get("usage") or {}
        tokens = usage.get("output_tokens", "unknown")
        out.append(("done", f"Finished in {seconds:.0f} s, {tokens} output tokens."))
    return out
