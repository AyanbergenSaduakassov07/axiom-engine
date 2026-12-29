"""Run one of the user's AI agents inside the app, limited to Axiom's tools.

The unmodified `claude` and `codex` programs use the user's own sign-in; Axiom never reads it.
One run at a time. Output, plan and API key are kept in memory only.
"""

import json
import os
import re
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError, field_validator

from app import providers

# curated, so the agent process does not inherit unrelated secrets
ENV = ("PATH", "HOME", "USER", "LOGNAME", "SHELL", "LANG", "LC_ALL", "TERM", "TMPDIR")
MAX_LINES = 400
PLAN_PROMPT = """Do not propose any change. Read the model, then plan the work for this goal as \
2 to 10 small ordered tasks. Each task must be one reviewable change that builds on the ones \
before it. Rate complexity: small (one or two elements), medium (a room or a floor edit), large \
(layout or many elements). End your answer with a JSON block:
```json
{"tasks": [{"title": "...", "prompt": "full instruction for another agent", \
"complexity": "small|medium|large", "discipline": "architecture|structure|..."}]}
```
Goal: """


class Task(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    prompt: str = Field(min_length=1, max_length=3000)
    complexity: Literal["small", "medium", "large"]
    discipline: str = Field(default="architecture", max_length=40)


class Plan(BaseModel):
    tasks: list[Task] = Field(min_length=1, max_length=10)


class Connection(BaseModel):
    """Which AI to use. The API key stays in memory."""

    provider: str = "claude"
    model: str = "sonnet"
    effort: str = ""
    base_url: str = ""
    api_key: str = Field(default="", repr=False, max_length=500)

    @field_validator("api_key")
    @classmethod
    def _plain_key(cls, value: str) -> str:
        value = value.strip()
        if value and not (value.isascii() and value.isprintable()):
            raise ValueError("the API key has characters a key cannot have")
        return value


class AgentRun:
    def __init__(self, data: Path) -> None:
        self.data = data
        self.lines: list[dict[str, str]] = []
        self.plan: list[dict[str, str]] = []
        self.plan_project = ""
        self.info: dict[str, Any] = {}  # the current or last run
        self.usage: dict[
            str, dict[str, float]
        ] = {}  # per provider, since the app started
        self.process: subprocess.Popen[str] | None = None
        self._lock = threading.Lock()
        # one working folder, so a follow-up can resume the same conversation
        self.cwd = tempfile.mkdtemp(prefix="axiom-agent-")
        self.session: tuple[str, str] | None = None  # (project id, claude session id)

    @property
    def running(self) -> bool:
        return self.process is not None and self.process.poll() is None

    def state(self) -> dict[str, Any]:
        return {
            "running": self.running,
            "providers": providers.available(),
            "lines": self.lines,
            "plan": self.plan,
            "plan_project": self.plan_project,
            "usage": self.usage,
            "info": self.info,
        }

    def reset(self) -> None:
        with self._lock:
            if self.running:
                raise ValueError("stop the current run first")
            self.lines, self.plan, self.session = [], [], None

    def start(self, project_id: str, prompt: str, using: Connection) -> None:
        self._launch(project_id, prompt, using, f"Propose this change:\n{prompt}")

    def make_plan(self, project_id: str, goal: str, using: Connection) -> None:
        self._launch(
            project_id, f"Plan: {goal}", using, PLAN_PROMPT + goal, planning=True
        )

    def run_task(self, project_id: str, index: int, using: Connection) -> None:
        if project_id != self.plan_project or not 0 <= index < len(self.plan):
            raise ValueError("there is no such task for this project")
        task = self.plan[index]
        if using.provider in providers.BY_COMPLEXITY:
            model, effort = providers.BY_COMPLEXITY[using.provider][task["complexity"]]
            update = {"model": model or using.model, "effort": effort}
            using = using.model_copy(update=update)
        label = f"Task {index + 1} ({using.provider} {using.model}): {task['title']}"
        order = f"You are the {task['discipline']} engineer. Propose this change:\n{task['prompt']}"
        self._launch(project_id, label, using, order, fresh=True)
        self.plan = [
            {**t, "status": "launched"} if i == index else t
            for i, t in enumerate(self.plan)
        ]

    def _launch(
        self, project_id: str, shown: str, using: Connection, order: str,
        planning: bool = False, fresh: bool = False,
    ) -> None:  # fmt: skip
        providers.validate(using.provider, using.model, using.base_url, using.effort)
        with self._lock:
            if self.running:
                raise ValueError("an agent run is already in progress")
            resume = ""
            if using.provider == "claude" and not fresh and self.session:
                resume = self.session[1] if self.session[0] == project_id else ""
            keep = self.lines if resume or fresh else []
            self.lines = [*keep, {"kind": "you", "text": shown[:2000]}]
            known = {m["id"]: m["context"] for m in providers.catalog()[using.provider]}
            self.info = {
                "provider": using.provider,
                "model": using.model,
                "effort": using.effort,
                "context_window": known.get(using.model),
            }
            env = {k: os.environ[k] for k in ENV if k in os.environ}
            if using.provider == "api":
                env |= {
                    "AXIOM_API_KEY": using.api_key,
                    "AXIOM_DATA_DIR": str(self.data),
                }
                env["PYTHONPATH"] = str(providers.SERVER)
            process = subprocess.Popen(
                providers.command(
                    using.provider,
                    using.model,
                    self.data,
                    resume,
                    using.base_url,
                    using.effort,
                ),
                cwd=self.cwd,  # not inside any project or the data folder
                env=env,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            self.process = process
        process.stdin.write(f"Project id: {project_id}. {order}")
        process.stdin.close()
        args = (process, project_id, planning, using.provider)
        threading.Thread(target=self._read, args=args, daemon=True).start()

    def retry(self) -> None:
        """Queue the last launched task again: its proposal was rejected or never made."""
        launched = [i for i, t in enumerate(self.plan) if t["status"] == "launched"]
        if launched and not self.running:
            last = launched[-1]
            self.plan = [
                {**t, "status": "queued"} if i == last else t
                for i, t in enumerate(self.plan)
            ]

    def cancel(self) -> None:
        if self.running:
            self.process.terminate()
            self._add("error", "Cancelled.")

    def _add(self, kind: str, text: str) -> None:
        self.lines = [*self.lines, {"kind": kind, "text": text[:2000]}][-MAX_LINES:]

    def _count(self, provider: str, used: dict[str, float]) -> None:
        if used:
            old = self.usage.get(provider, {})
            total = {k: old.get(k, 0) + v for k, v in used.items()}
            self.usage = {**self.usage, provider: total}

    def _read(
        self,
        process: subprocess.Popen[str],
        project_id: str,
        planning: bool,
        provider: str,
    ) -> None:
        reply = ""
        for raw in process.stdout:
            if process is not self.process:
                return
            self._count(provider, providers.usage_of(raw))
            self.info = {**self.info, **providers.info_of(raw)}
            if found := session_of(raw):
                self.session = (project_id, found)
            for kind, text in providers.parse(raw):
                reply += text + "\n" if kind == "agent" else ""
                self._add(kind, text)
        if process.wait() != 0:
            self._add("error", f"The agent stopped with code {process.returncode}.")
        elif planning:
            self.plan, self.plan_project = plan_of(reply), project_id
            if not self.plan:
                self._add("error", "The agent did not return a usable plan. Try again.")


def plan_of(reply: str) -> list[dict[str, str]]:
    """The last JSON block of a planner's answer, validated; empty if it is not a plan."""
    blocks = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", reply, re.DOTALL)
    try:
        plan = Plan.model_validate_json(blocks[-1])
    except (IndexError, ValidationError):
        return []
    return [{**task.model_dump(), "status": "queued"} for task in plan.tasks]


def session_of(raw: str) -> str:
    try:
        value = json.loads(raw).get("session_id", "")
    except (json.JSONDecodeError, AttributeError):
        return ""
    ok = isinstance(value, str) and re.fullmatch(r"[0-9a-f-]{36}", value)
    return value if ok else ""
