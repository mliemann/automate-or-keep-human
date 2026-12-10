"""Markdown results: the numbers the README quotes, regenerated from the seed."""

from __future__ import annotations

from .generate import generate_tasks
from .outcomes import ASSUMPTIONS, compare, robustness
from .score import Policy, place_all

NAMES = {"all_human": "All human", "governed": "Governed (default)",
         "volume_only": "Volume only", "automate_everything": "AI on everything"}


def build_report(seed: int, governed: Policy, volume_only: Policy, tasks_table: bool = True) -> str:
    tasks = generate_tasks(seed)
    rows = compare(tasks, [governed, volume_only])
    lines = [f"# Results (seed {seed}, synthetic)", "",
             f"{len(tasks)} tasks, {rows[0].hours_total:,.0f} all-human hours a month.", "",
             "| Policy | Automate / AI drafts / Keep human | Hours freed | Serious mistakes | "
             "Mistakes reaching customers |",
             "|---|---:|---:|---:|---:|"]
    for o in rows:
        lines.append(f"| {NAMES[o.name]} | {o.automate} / {o.draft} / {o.human} | "
                     f"{o.hours_freed:,.0f} ({o.freed_share:.1%}) | {o.serious:.1f} | "
                     f"{o.reach_customers:.1f} |")
    rob = robustness(governed, volume_only)
    lines += ["", f"Across {rob.seeds} other synthetic teams (seeds 1-{rob.seeds}):", "",
              "| Policy | Hours freed (mean) | Serious mistakes a month (mean) |",
              "|---|---:|---:|",
              f"| All human | 0.0% | {rob.human_serious:.1f} |",
              f"| Governed (default) | {rob.governed_freed_share:.1%} | {rob.governed_serious:.1f} |",
              f"| Volume only | {rob.volume_freed_share:.1%} | {rob.volume_serious:.1f} |",
              "",
              f"Governed has fewer serious mistakes than volume only in "
              f"{rob.governed_fewer_serious_than_volume} of {rob.seeds} teams, and fewer than an "
              f"all-human team in {rob.governed_beats_human_on_serious} of {rob.seeds}.",
              "", "Assumptions: " + ", ".join(f"{k} {v}" for k, v in ASSUMPTIONS.items()) + "."]
    if tasks_table:
        lines += ["", "## Placements (governed policy)", "",
                  "| Id | Task | Risk | Volume | Reversibility | Impact | Readiness | Placement | "
                  "Decided by |", "|---|---|---:|---:|---:|---:|---:|---|---|"]
        for p in place_all(tasks, governed):
            s = p.scores
            lines.append(f"| {p.task.task_id} | {p.task.name} | {s.risk} | {s.volume} | "
                         f"{s.reversibility} | {s.impact} | {p.readiness:.1f} | {p.label} | "
                         f"{p.guardrail or 'readiness'} |")
    return "\n".join(lines) + "\n"
