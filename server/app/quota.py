"""How much of each subscription is left, as the tool itself reports it. No tokens are spent.

Claude Code answers its own `/usage` command; Codex answers `account/rateLimits/read` on its
app server. Axiom never reads either sign-in.
"""

import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
from datetime import datetime
from typing import Any

from app.runner import ENV

CACHE_SECONDS = 60
CLAUDE_LINE = re.compile(
    r"^Current (.+?): (\d+)% used.*?resets (.+?)(?: \([^)]*\))?$", re.MULTILINE
)

_cache: dict[str, Any] = {"at": 0.0, "value": {}}
_lock = threading.Lock()


def parse_claude(text: str) -> list[dict[str, Any]]:
    return [
        {"window": name, "used": int(used), "resets": resets}
        for name, used, resets in CLAUDE_LINE.findall(text)
    ]


def parse_codex(result: dict[str, Any]) -> list[dict[str, Any]]:
    limits = result.get("rateLimits") or {}
    out = []
    for key in ("primary", "secondary"):
        window = limits.get(key)
        if not window:
            continue
        minutes = window.get("windowDurationMins") or 0
        name = "week" if minutes >= 10_000 else f"{minutes // 60}-hour"
        resets = window.get("resetsAt")
        out.append(
            {
                "window": name,
                "used": window.get("usedPercent", 0),
                "resets": datetime.fromtimestamp(resets).strftime("%b %d %H:%M")
                if resets
                else "",
            }
        )
    return out


def claude_quota() -> list[dict[str, Any]]:
    program = shutil.which("claude")
    if not program:
        return []
    command = [program, "-p", "/usage", "--output-format", "text"]
    # isolated like an agent run: no user settings or hooks, no unrelated secrets
    with tempfile.TemporaryDirectory(prefix="axiom-quota-") as cwd:
        done = subprocess.run(
            [*command, "--setting-sources", ""],
            cwd=cwd, env={k: os.environ[k] for k in ENV if k in os.environ},
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30, check=False,
        )  # fmt: skip
    return parse_claude(done.stdout)


def codex_quota() -> list[dict[str, Any]]:
    program = shutil.which("codex")
    if not program:
        return []
    process = subprocess.Popen(
        [program, "app-server"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
    )  # fmt: skip
    stop = threading.Timer(20, process.kill)
    stop.start()

    def send(message: dict[str, Any]) -> None:
        process.stdin.write(json.dumps(message) + "\n")
        process.stdin.flush()

    try:
        client = {"name": "axiom-agents", "version": "0.1"}
        send({"id": 1, "method": "initialize", "params": {"clientInfo": client}})
        for line in process.stdout:
            message = json.loads(line)
            if message.get("id") == 1:
                send({"method": "initialized"})
                send({"id": 2, "method": "account/rateLimits/read"})
            elif message.get("id") == 2:
                return parse_codex(message.get("result") or {})
        return []
    finally:
        stop.cancel()
        process.kill()
        process.wait()


def quota(fresh: bool = False) -> dict[str, list[dict[str, Any]]]:
    with _lock:
        if (
            not fresh
            and time.monotonic() - _cache["at"] < CACHE_SECONDS
            and _cache["value"]
        ):
            return _cache["value"]
        value = {}
        for name, read in (("claude", claude_quota), ("codex", codex_quota)):
            try:
                value[name] = read()
            except (
                OSError,
                ValueError,
                TypeError,
                AttributeError,
                OverflowError,
                subprocess.TimeoutExpired,
            ) as exc:
                logging.getLogger(__name__).warning(
                    "could not read %s limits: %s", name, exc
                )
                value[name] = []
        _cache.update(at=time.monotonic(), value=value)
        return value
