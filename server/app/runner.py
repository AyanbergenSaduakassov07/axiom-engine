"""Run one of the user's AI agents inside the app, limited to Axiom's tools.

The unmodified `claude` and `codex` programs use the user's own sign-in; Axiom never reads it.
One run at a time. Chat, plan and totals are kept in data_dir; the API key in memory only.
"""

import json
import os
import re
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
)

from app import history, providers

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


class QueuedTask(Task):
    """A task as the human edited it. Empty model and effort mean: pick by complexity."""

    model_config = ConfigDict(str_strip_whitespace=True)
    model: str = Field(default="", max_length=100)
    effort: str = Field(default="", max_length=20)
    provider: str = Field(default="", max_length=20)  # who model and effort are for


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
        self.history = data / "chat.sqlite"
        self.lines = history.load(self.history)
        saved = history.load_state(self.history)
        # by the current plan and its tasks
        self.spent = saved.get("spent", {"tasks": 0, "tokens": 0})
        self.caps = saved.get("caps", {"tasks": 0, "tokens": 0})  # last asked; 0: none
        self.secret = ""  # the API key in use, to keep it out of the chat
        self.reader: threading.Thread | None = None
        self._lines_lock = threading.RLock()
        self.plan: list[dict[str, Any]] = saved.get("plan", [])
        self.plan_project: str = saved.get("plan_project", "")
        self.info: dict[str, Any] = {}  # the current or last run
        self.usage: dict[str, dict[str, float]] = saved.get("usage", {})  # per provider
        self.process: subprocess.Popen[str] | None = None
        self._lock = threading.Lock()
        # one working folder, so a follow-up can resume the same conversation
        self.cwd = tempfile.mkdtemp(prefix="axiom-agent-")
        self.session: tuple[str, str] | None = None  # (project id, claude session id)
        self._requeue_unfinished()
        # the agent's own session did not survive, so the first message must not wipe the chat
        self.restored = bool(self.lines)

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
            "spent": self.spent,
            "caps": self.caps,
            "usage": self.usage,
            "info": self.info,
        }

    def reset(self) -> None:
        with self._lock:
            if self.running:
                raise ValueError("stop the current run first")
            self.plan, self.session, self.restored = [], None, False
            self.spent = {"tasks": 0, "tokens": 0}
            self._set_lines([])
            self._save()

    def start(self, project_id: str, prompt: str, using: Connection) -> None:
        self._launch(project_id, prompt, using, f"Propose this change:\n{prompt}")

    def make_plan(self, project_id: str, goal: str, using: Connection) -> None:
        self._launch(
            project_id, f"Plan: {goal}", using, PLAN_PROMPT + goal, planning=True
        )

    def edit_plan(
        self, project_id: str, done: int, tasks: list[dict[str, Any]], using: Connection
    ) -> None:
        """Replace the queued tasks. Launched ones are history and stay as they are."""
        edited = [QueuedTask.model_validate(t) for t in tasks]
        for t in edited:
            t.provider = (t.provider or using.provider) if t.model or t.effort else ""
            if t.provider:
                model = t.model or "default"
                providers.validate(t.provider, model, using.base_url, t.effort)
        with self._lock:
            if self.running:
                raise ValueError("stop the current run first")
            launched = [t for t in self.plan if t["status"] == "launched"]
            if project_id != self.plan_project or done != len(launched):
                raise ValueError("the plan changed; look at it and edit again")
            if done + len(edited) > 10:
                raise ValueError("a plan has at most 10 tasks")
            queued = [{**t.model_dump(), "status": "queued"} for t in edited]
            self.plan = [*launched, *queued]
            self.secret = using.api_key or self.secret  # to keep it off the disk
            self._save()

    def run_task(
        self, project_id: str, index: int, using: Connection,
        max_tasks: int = 0, max_tokens: int = 0,
    ) -> None:  # fmt: skip
        """Start one planned task, unless a spending cap (0 means none) is reached."""
        if project_id != self.plan_project or not 0 <= index < len(self.plan):
            raise ValueError("there is no such task for this project")
        self.caps = {"tasks": max_tasks, "tokens": max_tokens}
        self._save()
        task = self.plan[index]
        started, tokens = self.spent["tasks"], self.spent["tokens"]
        if max_tasks and started >= max_tasks:
            raise ValueError(
                f"spending cap reached: {started} of {max_tasks} tasks started. "
                "Raise the limit to continue."
            )
        if max_tokens and tokens >= max_tokens:
            raise ValueError(
                f"spending cap reached: {tokens:,.0f} tokens used, limit {max_tokens:,}. "
                "Raise the limit to continue."
            )
        if using.provider in providers.BY_COMPLEXITY:
            model, effort = providers.BY_COMPLEXITY[using.provider][task["complexity"]]
            update = {"model": model or using.model, "effort": effort}
            using = using.model_copy(update=update)
        if task.get("provider") == using.provider:
            update = {k: task[k] for k in ("model", "effort") if task[k]}
            using = using.model_copy(update=update)
        label = f"Task {index + 1} ({using.provider} {using.model}): {task['title']}"
        order = f"You are the {task['discipline']} engineer. Propose this change:\n{task['prompt']}"
        self._launch(project_id, label, using, order, fresh=True, index=index)

    def _launch(
        self, project_id: str, shown: str, using: Connection, order: str,
        planning: bool = False, fresh: bool = False, index: int | None = None,
    ) -> None:  # fmt: skip
        providers.validate(using.provider, using.model, using.base_url, using.effort)
        with self._lock:
            if self.running:
                raise ValueError("an agent run is already in progress")
            resume = ""
            if using.provider == "claude" and not fresh and self.session:
                resume = self.session[1] if self.session[0] == project_id else ""
            keep = self.lines if resume or fresh or self.restored else []
            self.restored = False
            self.secret = using.api_key
            if planning:
                self.spent = {"tasks": 0, "tokens": 0}
                self._save()
            self._set_lines([*keep, {"kind": "you", "text": self._clean(shown)}])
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
            task = None
            if index is not None:  # before the reader starts, which also writes these
                self.spent = {**self.spent, "tasks": self.spent["tasks"] + 1}
                # "unfinished" goes when the agent ends well; a restart before that requeues
                task = {**self.plan[index], "status": "launched", "unfinished": True}
                task.pop("interrupted", None)
                self.plan = [*self.plan[:index], task, *self.plan[index + 1 :]]
                self._save()
        process.stdin.write(f"Project id: {project_id}. {order}")
        process.stdin.close()
        counted = planning or task is not None
        args = (process, project_id, planning, using.provider, counted, task)
        self.reader = threading.Thread(target=self._read, args=args, daemon=True)
        self.reader.start()

    def retry(self) -> None:
        """Queue the last launched task again: its proposal was rejected or never made."""
        launched = [i for i, t in enumerate(self.plan) if t["status"] == "launched"]
        # after a restart the lost task is queued already; an earlier one must stay done
        interrupted = any(t.get("interrupted") for t in self.plan)
        if launched and not interrupted and not self.running:
            last = launched[-1]
            self.plan = [
                {**t, "status": "queued"} if i == last else t
                for i, t in enumerate(self.plan)
            ]
            self._save()

    def cancel(self) -> None:
        if self.running:
            self.process.terminate()
            self._add("error", "Cancelled.")

    def _add(self, kind: str, text: str) -> None:
        with self._lines_lock:
            line = {"kind": kind, "text": self._clean(text)}
            self._set_lines([*self.lines, line][-MAX_LINES:])

    def _clean(self, text: str) -> str:
        # shortcut: only the key in use is masked; it is not known after a restart
        return self._mask(text)[:2000]

    def _mask(self, text: str) -> str:
        if len(self.secret) >= 8:
            text = text.replace(self.secret, "[API key]")
        return text

    def _save(self) -> None:
        with self._lines_lock:
            plan = [
                {k: self._mask(v) if isinstance(v, str) else v for k, v in t.items()}
                for t in self.plan
            ]
            state = {"plan": plan, "plan_project": self.plan_project}
            state |= {"spent": self.spent, "caps": self.caps, "usage": self.usage}
            history.save_state(self.history, state)

    def _requeue_unfinished(self) -> None:
        """A task still running (or failed) when the app stopped is retryable, never done."""
        for i, task in enumerate(self.plan):
            if task.pop("unfinished", False) and task["status"] == "launched":
                self.plan[i] = {**task, "status": "queued", "interrupted": True}
                note = "was interrupted when the app stopped. It is queued again."
                self._add("error", f"Task {i + 1} {note}")
        self._save()

    def _set_lines(self, lines: list[dict[str, str]]) -> None:
        with self._lines_lock:
            self.lines = lines
            history.save(self.history, lines)

    def _count(self, provider: str, used: dict[str, float]) -> None:
        if used:
            old = self.usage.get(provider, {})
            total = {k: old.get(k, 0) + v for k, v in used.items()}
            self.usage = {**self.usage, provider: total}
            self._save()

    def _read(
        self,
        process: subprocess.Popen[str],
        project_id: str,
        planning: bool,
        provider: str,
        swarm: bool,
        task: dict[str, Any] | None,
    ) -> None:
        reply = ""
        for raw in process.stdout:
            # counted first: the tokens were spent even if a newer run has taken over
            used = providers.usage_of(raw)
            self._count(provider, used)
            if swarm and used:
                tokens = self.spent["tokens"] + used["input"] + used["output"]
                self.spent = {**self.spent, "tokens": tokens}
                self._save()
            if process is not self.process:
                return
            self.info = {**self.info, **providers.info_of(raw)}
            if found := session_of(raw):
                self.session = (project_id, found)
            for kind, text in providers.parse(raw):
                reply += text + "\n" if kind == "agent" else ""
                self._add(kind, text)
        if process.wait() != 0:
            self._add("error", f"The agent stopped with code {process.returncode}.")
        elif planning:
            self.plan, self.plan_project = plan_of(self._mask(reply)), project_id
            self._save()
            if not self.plan:
                self._add("error", "The agent did not return a usable plan. Try again.")
        elif task:
            self.plan = [
                {k: v for k, v in t.items() if k != "unfinished"} if t is task else t
                for t in self.plan
            ]
            self._save()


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
