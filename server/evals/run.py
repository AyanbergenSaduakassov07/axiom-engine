"""Does an agent model correctly? Small building tasks with automatic checks.

    uv run python -m evals.run [--provider claude] [--model haiku] [--effort low] [--only TASK ...]

Each task runs the real agent on a throwaway project and checks the proposal it made. This
spends your own quota, so the default is the cheapest model.
"""

import argparse
import sys
import tempfile
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from app import model
from app.runner import AgentRun, Connection
from app.store import Store
from evals.tasks import TASKS, Checks, Task

TIMEOUT = 240


def start_project(store: Store, setup: Sequence[dict[str, Any]]) -> str:
    """A throwaway project; the harness approves the setup in place of a human."""
    project = store.create_project("eval")
    if setup:
        p = store.propose(project, 0, list(setup), "eval setup")
        store.approve(p["id"], p["digest"], "eval setup")
    return project


def proposed(store: Store, project: str, base: int) -> dict[str, Any] | None:
    """The elements of the agent's newest proposal (the store lists newest first)."""
    for p in store.project(project)["proposals"]:
        if p["base"] == base:
            return p["result"]["elements"]
    return None


def grade(task: Task, elements: dict[str, Any] | None, said: str) -> Checks:
    if elements is None and not task.refuse:
        return {"made a proposal": False}
    before = (
        model.apply(model.empty(), list(task.setup))["elements"] if task.setup else {}
    )
    return task.check(elements, before, said)


def run_task(task: Task, using: Connection) -> tuple[Checks, AgentRun, float]:
    data = Path(tempfile.mkdtemp(prefix="axiom-eval-"))
    store = Store(data)
    project = start_project(store, task.setup)
    base = store.project(project)["head"]
    agent = AgentRun(data)
    started = time.monotonic()
    agent.start(project, task.prompt, using)
    while time.monotonic() - started < TIMEOUT:
        if (
            any(line["kind"] in ("done", "error") for line in agent.lines)
            and not agent.running
        ):
            break
        time.sleep(1)
    # a timeout or a crash must not pass a task that expects no proposal
    finished = agent.process.poll() == 0
    agent.cancel()
    seconds = time.monotonic() - started
    results = grade(task, proposed(store, project, base), said(agent))
    return {"agent finished": finished, **results}, agent, seconds


def said(agent: AgentRun) -> str:
    return " ".join(x["text"] for x in agent.lines if x["kind"] == "agent")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", default="claude")
    parser.add_argument("--model", default="haiku")
    parser.add_argument("--effort", default="low")
    parser.add_argument("--only", nargs="+", choices=TASKS, help="run just these tasks")
    args = parser.parse_args()
    using = Connection(provider=args.provider, model=args.model, effort=args.effort)
    failed = 0
    for name in args.only or TASKS:
        results, agent, seconds = run_task(TASKS[name], using)
        bad = [check for check, ok in results.items() if not ok]
        failed += bool(bad)
        verdict = "FAIL " + ", ".join(bad) if bad else "pass"
        sys.stdout.write(
            f"{name}: {verdict} ({len(results) - len(bad)}/{len(results)}, {seconds:.0f} s)\n"
        )
        if bad:
            for line in agent.lines[1:]:
                sys.stdout.write(f"  {line['kind']}: {line['text'][:400]}\n")
            sys.stdout.write(f"  data: {agent.data}\n")
        sys.stdout.flush()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
