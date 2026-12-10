"""What a placement would mean for one month of work: hours freed and mistakes that escape.

Placement only saw the pilot. Outcomes are scored against each task's hidden true AI
error rate, so a policy that trusted a lucky pilot pays for it here.

Assumptions (synthetic, stated once, used everywhere; see ASSUMPTIONS):

  Keep human       a person does it all; people get 2% of cases wrong.
  AI drafts        the AI drafts, a person reviews in 35% of the time and catches 85%
                   of the AI's mistakes.
  Automate         the AI does it; a person spot-checks 5% of the time and catches
                   nothing in practice. Every AI mistake escapes.

Two kinds of escaped mistake are counted:

  reach customers  escaped mistakes on tasks with customer impact 50 or more
  serious          escaped mistakes on tasks whose severity is 4 or 5 (money, contract,
                   data or trust lost), whatever the placement rule thought of them
"""

from __future__ import annotations

from dataclasses import dataclass

from .generate import Task, generate_tasks
from .score import AUTOMATE, DRAFT, HUMAN, Policy, place_all

ASSUMPTIONS = {
    "human_error_rate": 0.02,
    "review_catch_rate": 0.85,
    "review_time_share": 0.35,
    "monitor_time_share": 0.05,
    "customer_impact_min": 50,
    "serious_severity_min": 4,
}


def time_share(placement: str) -> float:
    return {HUMAN: 1.0, DRAFT: ASSUMPTIONS["review_time_share"],
            AUTOMATE: ASSUMPTIONS["monitor_time_share"]}[placement]


def escape_rate(task: Task, placement: str) -> float:
    if placement == HUMAN:
        return ASSUMPTIONS["human_error_rate"]
    if placement == DRAFT:
        return task.true_error_rate * (1 - ASSUMPTIONS["review_catch_rate"])
    return task.true_error_rate


@dataclass(frozen=True)
class Outcome:
    name: str
    automate: int
    draft: int
    human: int
    hours_total: float  # all-human hours for the month
    hours_spent: float
    reach_customers: float  # escaped mistakes per month, customer-facing tasks
    serious: float  # escaped mistakes per month, severity 4-5 tasks

    @property
    def hours_freed(self) -> float:
        return self.hours_total - self.hours_spent

    @property
    def freed_share(self) -> float:
        return self.hours_freed / self.hours_total if self.hours_total else 0.0


def evaluate(tasks: list[Task], placements: list[str], name: str) -> Outcome:
    total = spent = reach = serious = 0.0
    for t, p in zip(tasks, placements, strict=True):
        hours = t.volume * t.minutes / 60
        total += hours
        spent += hours * time_share(p)
        escaped = t.volume * escape_rate(t, p)
        if t.impact >= ASSUMPTIONS["customer_impact_min"]:
            reach += escaped
        if t.severity >= ASSUMPTIONS["serious_severity_min"]:
            serious += escaped
    return Outcome(name, placements.count(AUTOMATE), placements.count(DRAFT),
                   placements.count(HUMAN), total, spent, reach, serious)


def evaluate_policy(tasks: list[Task], policy: Policy) -> Outcome:
    return evaluate(tasks, [p.placement for p in place_all(tasks, policy)], policy.name)


def compare(tasks: list[Task], policies: list[Policy]) -> list[Outcome]:
    """All human, each policy, then AI on everything: the two ends bracket the policies."""
    n = len(tasks)
    return [
        evaluate(tasks, [HUMAN] * n, "all_human"),
        *(evaluate_policy(tasks, p) for p in policies),
        evaluate(tasks, [AUTOMATE] * n, "automate_everything"),
    ]


@dataclass(frozen=True)
class Robustness:
    seeds: int
    governed_freed_share: float  # mean
    volume_freed_share: float
    governed_serious: float  # mean per month
    volume_serious: float
    human_serious: float
    governed_beats_human_on_serious: int  # seeds where governed has fewer serious than all-human
    governed_fewer_serious_than_volume: int


def robustness(governed: Policy, volume_only: Policy, seeds: range = range(1, 31)) -> Robustness:
    g_share = v_share = g_ser = v_ser = h_ser = 0.0
    beats_h = beats_v = 0
    for seed in seeds:
        tasks = generate_tasks(seed)
        h = evaluate(tasks, [HUMAN] * len(tasks), "all_human")
        g = evaluate_policy(tasks, governed)
        v = evaluate_policy(tasks, volume_only)
        g_share += g.freed_share
        v_share += v.freed_share
        g_ser += g.serious
        v_ser += v.serious
        h_ser += h.serious
        beats_h += g.serious < h.serious
        beats_v += g.serious < v.serious
    n = len(seeds)
    return Robustness(n, g_share / n, v_share / n, g_ser / n, v_ser / n, h_ser / n, beats_h, beats_v)
