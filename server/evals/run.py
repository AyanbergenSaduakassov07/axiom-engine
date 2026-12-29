"""Does an agent model correctly? Small building tasks with automatic checks.

    uv run python -m evals.run [--provider claude] [--model haiku] [--effort low]

Each task runs the real agent on a throwaway project and checks the proposal it made. This
spends your own quota, so the default is the cheapest model.
"""

import argparse
import math
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from app.runner import AgentRun, Connection
from app.store import Store

TIMEOUT = 150


def of(elements: dict[str, Any], kind: str) -> list[dict[str, Any]]:
    return [e for e in elements.values() if e["type"] == kind]


def area(points: list[list[float]]) -> float:
    pairs = zip(points, points[1:] + points[:1], strict=True)
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in pairs)) / 2


def closed(walls: list[dict[str, Any]]) -> bool:
    """Every wall end meets another wall end."""
    ends = [tuple(round(v, 3) for v in w[k]) for w in walls for k in ("start", "end")]
    return bool(ends) and all(ends.count(e) >= 2 for e in ends)


def lengths(walls: list[dict[str, Any]]) -> list[float]:
    return sorted(round(math.dist(w["start"], w["end"]), 2) for w in walls)


TASKS = {
    "room": (
        (
            "Create one level and a closed rectangular room, 5 m by 4 m on wall centrelines, "
            "with one door and a space named Office."
        ),
        lambda e: {
            "four walls": len(of(e, "wall")) == 4,
            "sizes 4, 4, 5, 5": lengths(of(e, "wall")) == [4.0, 4.0, 5.0, 5.0],
            "walls close": closed(of(e, "wall")),
            "one door": len(of(e, "door")) == 1,
            "Office is 20 m2": [round(area(s["points"]), 1) for s in of(e, "space")]
            == [20.0],
        },
    ),
    "columns": (
        (
            "Create one level, lettered and numbered axes, and 9 columns 400 x 400 mm on a 3 x 3 "
            "grid with 6 m spacing."
        ),
        lambda e: {
            "nine columns": len(of(e, "column")) == 9,
            "400 mm": all(
                c.get("width", 0.4) == 0.4 == c.get("depth", 0.4)
                for c in of(e, "column")
            ),
            "6 m spacing": sorted(
                {
                    c["at"][0] - min(o["at"][0] for o in of(e, "column"))
                    for c in of(e, "column")
                }
            )
            == [0, 6, 12],
            "six axes": len(of(e, "grid")) == 6,
        },
    ),
}


def run_task(
    prompt: str, using: Connection
) -> tuple[dict[str, Any] | None, str, float]:
    data = Path(tempfile.mkdtemp())
    store = Store(data)
    project = store.create_project("eval")
    agent = AgentRun(data)
    started = time.monotonic()
    agent.start(project, prompt, using)
    while time.monotonic() - started < TIMEOUT:
        if (
            any(line["kind"] in ("done", "error") for line in agent.lines)
            and not agent.running
        ):
            break
        time.sleep(1)
    agent.cancel()
    proposals = store.project(project)["proposals"]
    said = next(
        (x["text"] for x in reversed(agent.lines) if x["kind"] in ("agent", "error")),
        "",
    )
    result = (
        store.proposal(proposals[-1]["id"])["result"]["elements"] if proposals else None
    )
    return result, said, time.monotonic() - started


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", default="claude")
    parser.add_argument("--model", default="haiku")
    parser.add_argument("--effort", default="low")
    args = parser.parse_args()
    using = Connection(provider=args.provider, model=args.model, effort=args.effort)
    failed = 0
    for name, (prompt, checks) in TASKS.items():
        elements, said, seconds = run_task(prompt, using)
        results = (
            checks(elements) if elements is not None else {"made a proposal": False}
        )
        bad = [check for check, ok in results.items() if not ok]
        failed += bool(bad)
        verdict = "FAIL " + ", ".join(bad) if bad else "pass"
        sys.stdout.write(
            f"{name}: {verdict} ({len(results) - len(bad)}/{len(results)}, {seconds:.0f} s)\n"
        )
        if bad:
            sys.stdout.write(f"  agent said: {said[:300]}\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
