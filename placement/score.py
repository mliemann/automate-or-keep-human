"""Score each task on four dimensions and place it: Automate, AI drafts, or Keep human.

The four dimensions (each 0-100):

  risk           how likely and how bad an AI mistake is. 60% from the pilot's error
                 rate (one-sided 95% upper bound, so a small pilot gets no benefit of
                 the doubt; capped at 15%) and 40% from the severity of one mistake.
  volume         how much work there is: log scale, 1 a month = 0, 5,000 a month = 100.
  reversibility  how easily a mistake is undone (higher = easier).
  impact         how directly a mistake reaches the customer (higher = more direct).

Placement, in this order (every step adds a plain-language reason):

  1. Guardrails that always keep a person in charge: risk at or above a limit, or
     a mistake that is both hard to undo and customer-facing.
  2. Readiness: a weighted average of (100 - risk), volume, reversibility and
     (100 - impact), with weights from a reviewed policy file.
     At or above the automate bar -> Automate; at or above the drafting bar ->
     AI drafts, a person approves; below -> Keep human.
  3. Autopilot cap: an Automate placement drops to AI drafts when customers see
     the result or a mistake is slow to undo.

The same rules run in the browser demo (placement/templates/demo.html); the tests
check both give identical placements and reasons.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

from .generate import Task

HERE = Path(__file__).resolve().parent
GOVERNED_POLICY = HERE / "policies" / "governed.json"
VOLUME_ONLY_POLICY = HERE / "policies" / "volume_only.json"

DIMENSIONS = ("risk", "volume", "reversibility", "impact")
AUTOMATE, DRAFT, HUMAN = "automate", "draft", "human"
LABELS = {AUTOMATE: "Automate", DRAFT: "AI drafts, person approves", HUMAN: "Keep human"}

Z_95_ONE_SIDED = 1.6448536269514722
RISK_ERROR_CAP = 0.15
VOLUME_TOP = 5000


def wilson_upper(errors: int, n: int, z: float = Z_95_ONE_SIDED) -> float:
    """One-sided upper confidence bound on an error rate (Wilson score)."""
    if n <= 0:
        return 1.0
    p = errors / n
    denom = 1 + z * z / n
    centre = p + z * z / (2 * n)
    spread = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return min(1.0, (centre + spread) / denom)


def round_half_up(x: float) -> int:
    """Same rounding as JavaScript's Math.round for the values used here."""
    return math.floor(x + 0.5)


def risk_score(task: Task) -> int:
    err = min(wilson_upper(task.pilot_errors, task.pilot_n) / RISK_ERROR_CAP, 1.0)
    return round_half_up(100 * (0.6 * err + 0.4 * (task.severity - 1) / 4))


def volume_score(volume: int) -> int:
    x = math.log10(max(volume, 1)) / math.log10(VOLUME_TOP)
    return round_half_up(100 * max(0.0, min(1.0, x)))


@dataclass(frozen=True)
class Scores:
    risk: int
    volume: int
    reversibility: int
    impact: int

    def readiness_factor(self, dim: str) -> int:
        """Each dimension as 'how much it favors AI', 0-100."""
        return {"risk": 100 - self.risk, "volume": self.volume,
                "reversibility": self.reversibility, "impact": 100 - self.impact}[dim]


def task_scores(task: Task) -> Scores:
    return Scores(risk_score(task), volume_score(task.volume), task.reversibility, task.impact)


@dataclass(frozen=True)
class Policy:
    name: str
    weights: dict[str, float]
    automate_min: float
    draft_min: float
    # Guardrails. None switches a guardrail off.
    keep_human_risk_min: float | None = None
    irreversible_below: float | None = None
    irreversible_impact_min: float | None = None
    autopilot_impact_max: float | None = None  # automate only if impact is below this
    autopilot_reversibility_min: float | None = None  # automate only if at least this

    def validate(self) -> None:
        if set(self.weights) != set(DIMENSIONS):
            raise ValueError(f"policy {self.name}: weights must be exactly {DIMENSIONS}")
        if any(w < 0 for w in self.weights.values()) or sum(self.weights.values()) <= 0:
            raise ValueError(f"policy {self.name}: weights must be >= 0 and not all zero")
        if not 0 <= self.draft_min <= self.automate_min <= 100:
            raise ValueError(f"policy {self.name}: need 0 <= draft_min <= automate_min <= 100")


def load_policy(path: Path = GOVERNED_POLICY) -> Policy:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    g = raw.get("guardrails") or {}
    policy = Policy(
        name=raw["name"],
        weights={k: float(v) for k, v in raw["weights"].items()},
        automate_min=float(raw["automate_min"]),
        draft_min=float(raw["draft_min"]),
        keep_human_risk_min=g.get("keep_human_risk_min"),
        irreversible_below=g.get("irreversible_below"),
        irreversible_impact_min=g.get("irreversible_impact_min"),
        autopilot_impact_max=g.get("autopilot_impact_max"),
        autopilot_reversibility_min=g.get("autopilot_reversibility_min"),
    )
    policy.validate()
    return policy


def readiness(scores: Scores, policy: Policy) -> float:
    total = sum(policy.weights[d] for d in DIMENSIONS)
    acc = 0.0
    for d in DIMENSIONS:
        acc += policy.weights[d] * scores.readiness_factor(d)
    return acc / total


@dataclass(frozen=True)
class Placement:
    task: Task
    scores: Scores
    readiness: float
    placement: str
    guardrail: str | None  # which rule decided it, if not readiness alone
    reasons: list[str] = field(default_factory=list)

    @property
    def label(self) -> str:
        return LABELS[self.placement]


def _fmt_int(n: int) -> str:
    return f"{n:,}"


def _dim_phrase(dim: str, task: Task, s: Scores) -> str:
    if dim == "volume":
        return f"it happens {_fmt_int(task.volume)} times a month"
    if dim == "risk":
        return f"risk of a mistake is {s.risk} out of 100"
    if dim == "reversibility":
        return f"undo score is {s.reversibility} out of 100"
    return f"customer impact is {s.impact} out of 100"


def _factor_reasons(task: Task, s: Scores, policy: Policy) -> list[str]:
    """Name the dimension that pushes hardest toward AI and the one that holds back most."""
    total = sum(policy.weights[d] for d in DIMENSIONS)
    pulls = [(policy.weights[d] / total * (s.readiness_factor(d) - 50), d)
             for d in DIMENSIONS if policy.weights[d] > 0]
    out = []
    best = max(pulls, key=lambda p: p[0])  # first in DIMENSIONS order wins a tie
    worst = min(pulls, key=lambda p: p[0])
    if best[0] > 0:
        out.append(f"Biggest point for AI: {_dim_phrase(best[1], task, s)}.")
    if worst[0] < 0:
        out.append(f"Biggest point against AI: {_dim_phrase(worst[1], task, s)}.")
    return out


def place(task: Task, policy: Policy) -> Placement:
    s = task_scores(task)
    r = readiness(s, policy)
    shown = round_half_up(r)
    reasons: list[str] = []
    p = policy

    if p.keep_human_risk_min is not None and s.risk >= p.keep_human_risk_min:
        reasons.append(
            f"Too risky for AI: risk of a mistake is {s.risk}, at or above the limit of "
            f"{p.keep_human_risk_min:g}. In a trial the AI got {task.pilot_errors} of "
            f"{task.pilot_n} cases wrong, and one mistake rates {task.severity} out of 5 for harm."
        )
        return Placement(task, s, r, HUMAN, "too risky", reasons + _factor_reasons(task, s, p))
    if (p.irreversible_below is not None and p.irreversible_impact_min is not None
            and s.reversibility < p.irreversible_below and s.impact >= p.irreversible_impact_min):
        reasons.append(
            f"A mistake here is hard to undo (undo score {s.reversibility}, below "
            f"{p.irreversible_below:g}) and the customer feels it directly (customer impact "
            f"{s.impact}, {p.irreversible_impact_min:g} or more)."
        )
        return Placement(task, s, r, HUMAN, "hard to undo, customer feels it",
                         reasons + _factor_reasons(task, s, p))

    guardrail = None
    if r >= p.automate_min:
        placement = AUTOMATE
        reasons.append(f"AI fit score {shown} clears the bar of {p.automate_min:g} for AI to do it alone.")
        if p.autopilot_impact_max is not None and s.impact >= p.autopilot_impact_max:
            placement, guardrail = DRAFT, "customer sees it"
            reasons.append(
                f"But customers see the result (customer impact {s.impact}, "
                f"{p.autopilot_impact_max:g} or more), so a person checks each one before it goes out."
            )
        elif (p.autopilot_reversibility_min is not None
              and s.reversibility < p.autopilot_reversibility_min):
            placement, guardrail = DRAFT, "slow to undo"
            reasons.append(
                f"But a mistake would be slow to undo (undo score {s.reversibility}, below "
                f"{p.autopilot_reversibility_min:g}), so a person checks each one first."
            )
    elif r >= p.draft_min:
        placement = DRAFT
        reasons.append(
            f"AI fit score {shown} is high enough for AI to draft ({p.draft_min:g} or more) "
            f"but not to act alone ({p.automate_min:g} or more)."
        )
    else:
        placement = HUMAN
        reasons.append(f"AI fit score {shown} is below {p.draft_min:g}, the bar for AI to even draft it.")
    return Placement(task, s, r, placement, guardrail, reasons + _factor_reasons(task, s, p))


def place_all(tasks: list[Task], policy: Policy) -> list[Placement]:
    return [place(t, policy) for t in tasks]
