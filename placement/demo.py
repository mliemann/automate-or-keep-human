"""Build the self-contained static demo page (docs/index.html).

The page embeds the synthetic tasks, both policies and the reference results as JSON,
and re-implements placement and the outcome model in plain JavaScript, so it opens
from file:// or GitHub Pages with no server and no network requests.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from .generate import DEFAULT_SEED, Task, generate_tasks
from .outcomes import ASSUMPTIONS, compare, robustness
from .score import (
    DIMENSIONS,
    GOVERNED_POLICY,
    LABELS,
    VOLUME_ONLY_POLICY,
    Policy,
    load_policy,
    place_all,
    task_scores,
)

TEMPLATE = Path(__file__).resolve().parent / "templates" / "demo.html"
PLACEHOLDER = "/*__LAB_DATA__*/"
TASK_FIELDS = ("task_id", "name", "area", "volume", "minutes", "severity", "reversibility",
               "impact", "pilot_n", "pilot_errors", "true_error_rate")


def _policy(p: Policy) -> dict:
    d = asdict(p)
    d["weights"] = {k: p.weights[k] for k in DIMENSIONS}
    return d


def lab_data(tasks: list[Task], seed: int) -> dict:
    governed, volume_only = load_policy(GOVERNED_POLICY), load_policy(VOLUME_ONLY_POLICY)
    rob = robustness(governed, volume_only)
    return {
        "seed": seed,
        "dimensions": list(DIMENSIONS),
        "labels": LABELS,
        "assumptions": ASSUMPTIONS,
        "policies": {"governed": _policy(governed), "volume_only": _policy(volume_only)},
        "fields": [*TASK_FIELDS, "risk", "volume_score"],
        "tasks": [
            [*(getattr(t, f) for f in TASK_FIELDS), s.risk, s.volume]
            for t in tasks
            for s in [task_scores(t)]
        ],
        "reference": {
            "governed": [p.placement for p in place_all(tasks, governed)],
            "compare": [asdict(o) | {"hours_freed": o.hours_freed, "freed_share": o.freed_share}
                        for o in compare(tasks, [governed, volume_only])],
            "robustness": asdict(rob),
        },
    }


def build_demo_html(tasks: list[Task] | None = None, seed: int = DEFAULT_SEED) -> str:
    if tasks is None:
        tasks = generate_tasks(seed)
    payload = json.dumps(lab_data(tasks, seed), separators=(",", ":"))
    payload = payload.replace("</", "<\\/")  # never let data close the <script> tag
    template = TEMPLATE.read_text(encoding="utf-8")
    if PLACEHOLDER not in template:
        raise RuntimeError("demo template is missing its data placeholder")
    return template.replace(PLACEHOLDER, payload)


def write_demo(out: Path, seed: int = DEFAULT_SEED) -> Path:
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(build_demo_html(seed=seed).encode("utf-8"))  # LF on every OS
    return out
