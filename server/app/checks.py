"""Kazakh norm checks on a proposed model, run by Axiom BIM so the rules live in one place.

Axiom BIM is a sibling checkout (AXIOM_BIM_DIR). Its rules are drafts that no engineer has verified.
If it is missing or fails, the result is "unavailable", never a pass.
"""

import json
import logging
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any

BUILDING_USES = (
    "residential", "school", "preschool", "healthcare", "public", "administrative", "multifunctional",
)  # fmt: skip
DISCLAIMER = "Draft rules, not verified by an engineer. Not a compliance check."
MAX_FINDINGS = 40

SCRIPT = """
import collections, json, sys
from pathlib import Path
from axiom.rules.kz_norms import run_norms
out = run_norms(Path(sys.argv[1]), 0, building_use=sys.argv[2])
counts = collections.Counter()
for by_status in out.counts.values():
    counts.update(by_status)
problems = [
    {"rule": f.rule_id, "status": str(f.status), "element": f.element_name, "message": f.message[:400]}
    for f in out.findings if str(f.status) in ("fail", "warning", "error")
]
print(json.dumps({"rules": len(out.rules), "counts": counts, "findings": problems}, ensure_ascii=False))
"""


def bim_dir() -> Path:
    default = Path(__file__).resolve().parents[3] / "axiom-bim-dev"
    return Path(os.environ.get("AXIOM_BIM_DIR") or default)


def unavailable(reason: str) -> dict[str, Any]:
    return {"status": "unavailable", "reason": reason, "note": DISCLAIMER}


def check(ifc: bytes, building_use: str) -> dict[str, Any]:
    if building_use not in BUILDING_USES:
        raise ValueError(f"building_use must be one of {', '.join(BUILDING_USES)}")
    directory = bim_dir()
    if not (directory / "src" / "axiom" / "rules" / "kz_norms").is_dir():
        return unavailable("Axiom BIM was not found; set AXIOM_BIM_DIR")
    env = {
        k: os.environ[k] for k in ("PATH", "HOME", "TMPDIR", "LANG") if k in os.environ
    }
    with tempfile.TemporaryDirectory(prefix="axiom-check-") as tmp:
        model = Path(tmp) / "model.ifc"
        model.write_bytes(ifc)
        command = [
            "uv",
            "run",
            "--frozen",
            "--directory",
            str(directory),
            "python",
            "-c",
            SCRIPT,
        ]
        try:
            run = subprocess.run(
                [*command, str(model), building_use],
                env=env,
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
            if run.returncode != 0:
                logging.getLogger(__name__).warning(
                    "norm check failed: %s", run.stderr[-800:]
                )
                return unavailable("the norm checker failed; see the server log")
            result = json.loads(run.stdout.strip().splitlines()[-1])
        except (
            OSError,
            subprocess.TimeoutExpired,
            json.JSONDecodeError,
            IndexError,
        ) as exc:
            return unavailable(
                f"the norm checker did not finish ({type(exc).__name__})"
            )
    return {
        "status": "done",
        "building_use": building_use,
        "note": DISCLAIMER,
        "total_findings": len(result["findings"]),
        **result,
        "findings": result["findings"][:MAX_FINDINGS],
    }
