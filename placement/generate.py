"""Synthetic catalog of Customer Success tasks, from a fixed seed.

Every task, number and pilot result here is made up. The catalog lists generic CS
work (no company, product, customer or tool names). For each task the generator
draws a monthly volume, the minutes a person spends per instance, how easy a
mistake is to undo, how directly a mistake reaches a customer, and the result of
a small AI pilot (how many of the pilot cases the AI got wrong).

Each task also carries a hidden "true" AI error rate. Placement never sees it:
placement only sees the pilot, the way a real team only sees its pilot. The
outcome model (outcomes.py) scores a placement against the true rate, which is
what makes the comparison a fair test rather than a self-fulfilling one.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

DEFAULT_SEED = 42

# name, area, base monthly volume, base minutes per instance, true AI error rate,
# severity of a mistake (1 = cosmetic .. 5 = money, contract, data or trust lost),
# base reversibility (0 = cannot be undone .. 100 = undone in a click),
# base customer impact (0 = internal only .. 100 = lands directly on the customer).
CATALOG: list[tuple[str, str, int, float, float, int, int, int]] = [
    ("Tag and route inbound tickets", "Support", 3000, 2, 0.03, 1, 95, 10),
    ("Answer how-to questions from the help center", "Support", 1200, 8, 0.05, 2, 85, 55),
    ("Summarize a long ticket thread for handoff", "Support", 400, 10, 0.05, 1, 95, 5),
    ("Close tickets idle for 14 days", "Support", 900, 1, 0.01, 1, 90, 30),
    ("Reply to a billing dispute", "Support", 120, 20, 0.12, 4, 40, 85),
    ("Answer a security or data-breach question", "Support", 30, 30, 0.15, 5, 15, 90),
    ("Write a known-issue update to affected customers", "Support", 40, 25, 0.08, 3, 35, 80),
    ("Send the onboarding welcome sequence", "Onboarding", 250, 5, 0.02, 1, 70, 45),
    ("Book kickoff call times", "Onboarding", 200, 6, 0.03, 1, 90, 35),
    ("Draft a tailored onboarding plan", "Onboarding", 180, 45, 0.10, 2, 85, 50),
    ("Nudge users who stalled during setup", "Onboarding", 600, 4, 0.04, 1, 90, 40),
    ("Run the kickoff call", "Onboarding", 180, 60, 0.30, 3, 30, 90),
    ("Prepare a quarterly review deck from usage data", "Accounts", 90, 120, 0.09, 2, 90, 40),
    ("Write meeting notes and action items", "Accounts", 700, 12, 0.05, 1, 95, 15),
    ("Log call notes in the CRM", "Accounts", 900, 6, 0.04, 1, 95, 5),
    ("Update contact roles after an email bounce", "Accounts", 300, 4, 0.03, 1, 90, 10),
    ("Flag accounts whose usage dropped", "Accounts", 500, 5, 0.06, 2, 95, 5),
    ("Write an executive sponsor check-in email", "Accounts", 150, 15, 0.08, 2, 55, 65),
    ("Handle an executive escalation", "Accounts", 25, 90, 0.25, 5, 20, 95),
    ("Deliver a price increase message", "Accounts", 60, 30, 0.12, 4, 25, 90),
    ("Send renewal reminders 90 days out", "Renewals", 350, 4, 0.02, 2, 75, 50),
    ("Write renewal forecast notes", "Renewals", 120, 20, 0.08, 2, 90, 5),
    ("Negotiate a renewal discount", "Renewals", 70, 90, 0.25, 5, 15, 90),
    ("Issue a service credit", "Renewals", 80, 15, 0.06, 4, 30, 70),
    ("Change contract terms in the billing system", "Renewals", 50, 25, 0.07, 5, 20, 80),
    ("Draft an expansion proposal", "Renewals", 60, 60, 0.12, 3, 70, 70),
    ("Send a save offer to a customer who wants to cancel", "Renewals", 45, 30, 0.15, 4, 30, 85),
    ("Process a data-deletion request", "Data and admin", 40, 20, 0.04, 5, 5, 85),
    ("Merge duplicate account records", "Data and admin", 200, 8, 0.05, 3, 25, 15),
    ("Grant or remove user access on request", "Data and admin", 400, 5, 0.03, 4, 60, 70),
    ("Export a usage report for a customer", "Data and admin", 250, 10, 0.03, 2, 85, 50),
    ("Translate help-center replies", "Data and admin", 300, 10, 0.05, 2, 80, 55),
    ("Refresh account health scores weekly", "Health and risk", 1000, 2, 0.05, 2, 95, 5),
    ("Write a churn-risk summary for the team", "Health and risk", 120, 20, 0.08, 2, 95, 10),
    ("Decide whether to escalate an at-risk account", "Health and risk", 60, 30, 0.20, 4, 50, 60),
    ("Follow up on a satisfaction survey", "Health and risk", 500, 3, 0.02, 1, 80, 40),
]


@dataclass(frozen=True)
class Task:
    task_id: str
    name: str
    area: str
    volume: int  # instances per month
    minutes: float  # a person's handling time per instance
    severity: int  # 1..5, how bad one mistake is
    reversibility: int  # 0..100, higher = easier to undo
    impact: int  # 0..100, higher = lands more directly on the customer
    pilot_n: int  # cases in the AI pilot
    pilot_errors: int  # cases the AI got wrong in the pilot
    true_error_rate: float  # hidden from placement; used only to score outcomes


def _clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def generate_tasks(seed: int = DEFAULT_SEED) -> list[Task]:
    """Draw one synthetic team's month of CS work. Same seed, same tasks, on any OS."""
    rng = random.Random(seed)
    tasks = []
    for i, (name, area, vol, mins, err, sev, rev, imp) in enumerate(CATALOG, start=1):
        volume = max(5, round(vol * math.exp(rng.gauss(0, 0.25))))
        minutes = round(mins * math.exp(rng.gauss(0, 0.15)), 1)
        reversibility = round(_clamp(rev + rng.gauss(0, 6), 0, 100))
        impact = round(_clamp(imp + rng.gauss(0, 6), 0, 100))
        true_err = round(_clamp(err * math.exp(rng.gauss(0, 0.3)), 0.001, 0.6), 4)
        pilot_n = int(_clamp(round(volume * 0.5), 30, 200))
        pilot_errors = sum(1 for _ in range(pilot_n) if rng.random() < true_err)
        tasks.append(Task(f"T{i:02d}", name, area, volume, minutes, sev, reversibility, impact,
                          pilot_n, pilot_errors, true_err))
    return tasks
