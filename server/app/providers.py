"""How each AI is started and how its output is read. Every one gets Axiom's tools only."""

import json
import shutil
import sys
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

SERVER = Path(__file__).resolve().parents[1]
TOOLS = (
    "list_projects",
    "model_query",
    "propose_change",
    "proposal_status",
    "check_proposal",
)
# models a run may ask for; an API provider takes any model name
MODELS = {"claude": ("sonnet", "opus", "haiku"), "codex": ("low", "medium", "high")}
BY_COMPLEXITY = {
    "claude": {"small": "haiku", "medium": "sonnet", "large": "opus"},
    "codex": {"small": "low", "medium": "medium", "large": "high"},
}
CODEX_OFF = (
    "shell_tool", "unified_exec", "apps", "plugins", "browser_use", "computer_use",
    "image_generation", "goals", "multi_agent", "in_app_browser", "hooks",  # code_mode_host stays: Codex calls MCP tools through it
)  # fmt: skip
NOTES = {
    "claude": "Your Claude plan. Only Axiom tools; your own instructions are not loaded.",
    "codex": "Your ChatGPT plan. Read-only sandbox, but Codex can still read files on this "
    "computer and loads your global Codex instructions.",
    "api": "Any OpenAI-compatible API. Only Axiom tools. The key is kept in memory, never saved.",
}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: object) -> None:
        return None  # the key must not follow a redirect to another host


def available() -> list[dict[str, Any]]:
    return [
        {
            "id": name,
            "installed": name == "api" or bool(shutil.which(name)),
            "models": list(MODELS.get(name, ())),
            "note": note,
        }
        for name, note in NOTES.items()
    ]


def validate(provider: str, model: str, base_url: str) -> None:
    if provider not in NOTES:
        raise ValueError("unknown provider")
    if provider in MODELS:
        if model not in MODELS[provider]:
            raise ValueError(f"model must be one of {', '.join(MODELS[provider])}")
        return
    url = urlsplit(base_url)
    local = url.scheme == "http" and url.hostname in ("127.0.0.1", "localhost")
    if not (url.scheme == "https" and url.hostname) and not local:
        raise ValueError("the API address must use https (http only for this computer)")
    if not model:
        raise ValueError("name the model to use")


def command(
    provider: str, model: str, data: Path, resume: str = "", base_url: str = ""
) -> list:
    env = {"AXIOM_DATA_DIR": str(data), "PYTHONPATH": str(SERVER)}
    mcp = {"command": sys.executable, "args": ["-m", "app.mcp_server"], "env": env}
    if provider == "api":
        return [sys.executable, "-m", "app.api_agent", base_url, model]
    if provider == "codex":
        toml_env = ",".join(f"{k}={json.dumps(v)}" for k, v in env.items())
        settings = (
            'approval_policy="never"',
            "project_doc_max_bytes=0",
            f"model_reasoning_effort={json.dumps(model)}",
            f"mcp_servers.axiom.command={json.dumps(mcp['command'])}",
            f"mcp_servers.axiom.args={json.dumps(mcp['args'])}",
            f"mcp_servers.axiom.env={{{toml_env}}}",
            'mcp_servers.axiom.default_tools_approval_mode="approve"',
        )
        return [
            shutil.which("codex") or "codex", "exec", "--json", "--ephemeral",
            "--ignore-user-config", "--ignore-rules", "--skip-git-repo-check", "-s", "read-only",
            *(part for name in CODEX_OFF for part in ("--disable", name)),
            *(part for value in settings for part in ("-c", value)),
            "-",
        ]  # fmt: skip
    return [
        shutil.which("claude") or "claude", "-p", "--output-format", "stream-json", "--verbose",
        "--mcp-config", json.dumps({"mcpServers": {"axiom": mcp}}), "--strict-mcp-config",
        "--setting-sources", "",  # none of the user's own instructions or hooks
        "--tools", "", "--permission-mode", "dontAsk", "--model", model,
        *(["--resume", resume] if resume else []),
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
