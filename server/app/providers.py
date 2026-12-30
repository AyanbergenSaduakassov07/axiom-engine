"""How each AI is started and how its output is read. Every one gets Axiom's tools only."""

import functools
import json
import re
import shutil
import subprocess
import sys
import threading
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

SERVER = Path(__file__).resolve().parents[1]
TOOLS = (
    "list_projects",
    "model_query",
    "propose_change",
    "draft_start",
    "draft_stage",
    "draft_submit",
    "proposal_status",
    "check_proposal",
)
CLAUDE_EFFORT = ("low", "medium", "high", "xhigh", "max")
# aliases always point at the newest model of each family
CLAUDE_MODELS = ("fable", "opus", "sonnet", "haiku")
BY_COMPLEXITY = {
    "claude": {
        "small": ("haiku", "low"),
        "medium": ("sonnet", "medium"),
        "large": ("opus", "high"),
    },
    "codex": {"small": ("", "low"), "medium": ("", "medium"), "large": ("", "high")},
}
SAFE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,99}")
CODEX_OFF = (
    "shell_tool", "unified_exec", "apps", "plugins", "browser_use", "computer_use",
    "image_generation", "goals", "multi_agent", "in_app_browser", "hooks",  # code_mode_host stays: Codex calls MCP tools through it
)  # fmt: skip
NOTES = {
    "claude": "Your Claude plan. Only Axiom tools; your own instructions are not loaded.",
    "codex": "Your ChatGPT plan. Read-only sandbox, but Codex can still read files on this "
    "computer and loads your global Codex instructions.",
    "mcp": "Connect any MCP client with the settings below. It proposes; you approve here.",
    "api": "Any OpenAI-compatible API. Only Axiom tools. The key is kept in memory, never saved.",
}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: object) -> None:
        return None  # the key must not follow a redirect to another host


def _ask(*command: str) -> str:
    try:
        done = subprocess.run(
            command, capture_output=True, text=True, timeout=30, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return done.stdout


def codex_models() -> list[dict[str, Any]]:
    try:
        found = json.loads(_ask("codex", "debug", "models"))["models"]
        return [
            {
                "id": m["slug"],
                "label": m.get("display_name") or m["slug"],
                "efforts": [
                    e["effort"] for e in m.get("supported_reasoning_levels", [])
                ],
                "context": m.get("context_window"),
            }
            for m in found
            if m.get("visibility") == "list"
        ]
    except (json.JSONDecodeError, KeyError, TypeError):
        return []


def antigravity_models() -> list[dict[str, Any]]:
    lines = [
        line.split("\t")[:2]  # later columns are not ours
        for line in _ask("agy", "models").splitlines()
        if "\t" in line
    ]
    return [
        {"id": i, "label": label, "efforts": [], "context": None} for i, label in lines
    ]


@functools.lru_cache(maxsize=1)
def _catalog() -> dict[str, list[dict[str, Any]]]:
    claude = [
        {"id": m, "label": m.title(), "efforts": list(CLAUDE_EFFORT), "context": None}
        for m in CLAUDE_MODELS
    ]
    return {
        "claude": claude,
        "codex": codex_models(),
        "api": [],
        "mcp": antigravity_models(),
    }


_catalog_lock = threading.Lock()


def catalog() -> dict[str, list[dict[str, Any]]]:
    """What each installed tool says it offers; asked once per app start or on refresh."""
    with _catalog_lock:  # lru_cache alone lets concurrent first calls all ask
        return _catalog()


catalog.cache_clear = _catalog.cache_clear


def available() -> list[dict[str, Any]]:
    programs = {"claude": "claude", "codex": "codex", "mcp": "agy"}
    return [
        {
            "id": name,
            "installed": name not in programs or bool(shutil.which(programs[name])),
            "models": catalog()[name],
            "note": note,
        }
        for name, note in NOTES.items()
    ]


def validate(provider: str, model: str, base_url: str, effort: str = "") -> None:
    if provider not in ("claude", "codex", "api"):
        raise ValueError("unknown provider")
    if model and not SAFE_NAME.fullmatch(model):
        raise ValueError("that is not a model name")
    if effort and effort not in (
        *CLAUDE_EFFORT,
        "ultra",
        "persistent",
        "minimal",
        "none",
    ):
        raise ValueError("unknown effort level")
    if provider != "api":
        return
    url = urlsplit(base_url)
    local = url.scheme == "http" and url.hostname in ("127.0.0.1", "localhost")
    if not (url.scheme == "https" and url.hostname) and not local:
        raise ValueError("the API address must use https (http only for this computer)")
    if not model:
        raise ValueError("name the model to use")


def command(
    provider: str,
    model: str,
    data: Path,
    resume: str = "",
    base_url: str = "",
    effort: str = "",
    run_id: str = "",
) -> list:
    env = {"AXIOM_DATA_DIR": str(data), "PYTHONPATH": str(SERVER)}
    env |= {"AXIOM_RUN_ID": run_id} if run_id else {}
    mcp = {"command": sys.executable, "args": ["-m", "app.mcp_server"], "env": env}
    if provider == "api":
        return [sys.executable, "-m", "app.api_agent", base_url, model, effort]
    if provider == "codex":
        toml_env = ",".join(f"{k}={json.dumps(v)}" for k, v in env.items())
        settings = (
            'approval_policy="never"',
            "project_doc_max_bytes=0",
            f"mcp_servers.axiom.command={json.dumps(mcp['command'])}",
            f"mcp_servers.axiom.args={json.dumps(mcp['args'])}",
            f"mcp_servers.axiom.env={{{toml_env}}}",
            'mcp_servers.axiom.default_tools_approval_mode="approve"',
        )
        return [
            shutil.which("codex") or "codex", "exec", "--json", "--ephemeral",
            "--ignore-user-config", "--ignore-rules", "--skip-git-repo-check", "-s", "read-only",
            *(part for name in CODEX_OFF for part in ("--disable", name)),
            *(["-m", model] if model else []),
            *(["-c", f"model_reasoning_effort={json.dumps(effort)}"] if effort else []),
            *(part for value in settings for part in ("-c", value)),
            "-",
        ]  # fmt: skip
    return [
        shutil.which("claude") or "claude", "-p", "--output-format", "stream-json", "--verbose",
        "--include-partial-messages",
        "--mcp-config", json.dumps({"mcpServers": {"axiom": mcp}}), "--strict-mcp-config",
        "--setting-sources", "",  # none of the user's own instructions or hooks
        "--tools", "", "--permission-mode", "dontAsk", "--model", model,
        *(["--resume", resume] if resume else []),
        *(["--effort", effort] if effort else []),
        "--allowedTools", ",".join(f"mcp__axiom__{t}" for t in TOOLS),
    ]  # fmt: skip


def _tool(name: str, arguments: Any) -> tuple[str, str]:
    operations = arguments.get("operations") if isinstance(arguments, dict) else None
    count = len(operations) if isinstance(operations, list) else 0
    name = name.removeprefix("mcp__axiom__")
    return ("tool", f"{name} ({count} operations)" if count else name)


def parse(raw: str) -> list[tuple[str, str]]:
    """One output line (Claude, Codex or API agent) into (kind, text); unknown is left out."""
    try:
        event = json.loads(raw)
    except json.JSONDecodeError:
        noise = raw.startswith("Reading ") or not raw.strip()
        return [] if noise else [("error", raw.strip())]
    if not isinstance(event, dict):
        return []
    kind = event.get("type")
    out: list[tuple[str, str]] = []
    if "axiom" in event:
        return [(event["axiom"], event.get("text", ""))]
    if kind == "assistant":
        for block in event.get("message", {}).get("content", []):
            if block.get("type") == "text":
                out.append(("agent", block["text"].replace("**", "")))
            elif block.get("type") == "tool_use":
                out.append(_tool(block.get("name", "tool"), block.get("input", {})))
    elif kind == "user":
        content = event.get("message", {}).get("content", [])
        for block in content if isinstance(content, list) else []:
            if block.get("is_error"):
                out.append(("error", json.dumps(block.get("content"))))
    elif kind == "item.completed":
        item = event.get("item", {})
        if item.get("type") == "agent_message":
            out.append(("agent", item.get("text", "").replace("**", "")))
        elif item.get("type") == "mcp_tool_call":
            out.append(_tool(item.get("tool", "tool"), item.get("arguments")))
        elif item.get("type") == "error":
            out.append(("error", item.get("message", "")))
    elif kind in ("result", "turn.completed"):
        tokens = (event.get("usage") or {}).get("output_tokens", "unknown")
        seconds = event.get("duration_ms")
        took = f" in {seconds / 1000:.0f} s" if seconds else ""
        out.append(("done", f"Finished{took}, {tokens} output tokens."))
    elif kind in ("error", "turn.failed"):
        out.append(("error", str(event.get("message") or event.get("error"))))
    return out


def delta_of(raw: str) -> str:
    """The piece of reply text a line carries while it is still being written."""
    try:
        event = json.loads(raw)
        if event.get("type") == "stream_event":  # Claude; Codex sends none
            event = event["event"]["delta"]
            return event["text"] if event["type"] == "text_delta" else ""
        return str(event["text"]) if event.get("type") == "delta" else ""
    except (json.JSONDecodeError, AttributeError, KeyError, TypeError):
        return ""


def usage_of(raw: str) -> dict[str, float]:
    """Tokens and cost a run reported, from any provider; empty if the line has none."""
    try:
        event = json.loads(raw)
        if event.get("type") not in ("result", "turn.completed", "usage"):
            return {}
        used = event["usage"]
        keys = (
            "input_tokens",
            "cache_read_input_tokens",
            "cache_creation_input_tokens",
        )
        return {
            "input": sum(used.get(k) or 0 for k in keys),
            "output": used.get("output_tokens") or 0,
            "cost_usd": event.get("total_cost_usd") or 0,
        }
    except (json.JSONDecodeError, AttributeError, KeyError, TypeError):
        return {}


def api_models(base_url: str, key: str) -> list[str]:
    """The models an OpenAI-compatible API offers right now."""
    validate("api", "any", base_url)
    request = urllib.request.Request(base_url.rstrip("/") + "/models")
    if key:
        request.add_header("Authorization", f"Bearer {key}")
    with urllib.request.build_opener(NoRedirect).open(request, timeout=20) as response:
        data = json.load(response)["data"]
    return sorted(str(m["id"]) for m in data)[:500]


def info_of(raw: str) -> dict[str, Any]:
    """Which model answered, how full its context is and the plan limit, when a line says so."""
    try:
        event = json.loads(raw)
        kind = event.get("type")
        if kind == "system" and event.get("subtype") == "init":
            return {"model": event["model"]}
        if kind in ("assistant", "usage"):
            used = event["usage"] if kind == "usage" else event["message"]["usage"]
            keys = (
                "input_tokens",
                "cache_read_input_tokens",
                "cache_creation_input_tokens",
            )
            return {
                "context_used": sum(used.get(k) or 0 for k in (*keys, "output_tokens"))
            }
        if kind == "result":
            windows = [
                m.get("contextWindow") or 0 for m in event["modelUsage"].values()
            ]
            return {"context_window": max(windows)} if windows else {}
        if kind == "rate_limit_event":
            limit = event["rate_limit_info"]
            keys = ("status", "rateLimitType", "resetsAt", "utilization")
            return {"limit": {k: limit[k] for k in keys if k in limit}}
    except (json.JSONDecodeError, AttributeError, KeyError, TypeError, ValueError):
        pass
    return {}
