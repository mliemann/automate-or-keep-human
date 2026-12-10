# Automate or keep human

[![check](https://github.com/mliemann/automate-or-keep-human/actions/workflows/check.yml/badge.svg)](https://github.com/mliemann/automate-or-keep-human/actions/workflows/check.yml)

**Live demo:** <https://mliemann.github.io/automate-or-keep-human/> ·
**Repository:** <https://github.com/mliemann/automate-or-keep-human>

**Which Customer Success tasks should AI handle, and which need a person?**

This project answers that with a short set of written rules. It rates 36 everyday
Customer Success tasks on four things, sorts each one into **Automate**, **AI drafts,
a person approves**, or **Keep human**, and explains every decision in plain words.
Then it shows what the choice costs: team hours saved against mistakes that slip
through.

Everything here is made up for the demo: the tasks, the trial results, the volumes
and every number. Nothing is real customer or company data.

![The demo: rules on the left, the three groups of tasks, and the cost of the choice](docs/screenshots/demo-light.png)

## What it shows

A way to decide what AI should do that anyone can read and check. Each task gets a
verdict and the reasons behind it, for example:

> **Reply to a billing dispute: Keep human.**
> Too risky for AI: risk of a mistake is 90, at or above the limit of 75. In a trial
> the AI got 12 of 66 cases wrong, and one mistake rates 4 out of 5 for harm.

> **Answer how-to questions from the help center: AI drafts, a person approves.**
> The AI fit score is high enough for AI to draft but not to act alone.

## Why it matters

Customer Success teams are under pressure to "use AI" everywhere. Two things go
wrong:

- **Hand AI the wrong work** (a billing dispute, a price increase, a contract change)
  and customers see the mistakes. Some of those mistakes cost money or trust and
  can't be taken back.
- **Hold back everywhere** and people stay buried in routine work that AI could do
  well, like tagging tickets or writing up call notes.

Most teams decide case by case, on gut feel, so nobody can explain later why one task
was automated and another wasn't.

## What it solves

- **A clear, repeatable decision.** The same four questions for every task, with the
  weights and limits written in one file a leader owns and can change.
- **Safety rules that can't be outvoted.** Work that is too risky, or that is hard to
  undo and felt directly by the customer, always stays with a person, however much
  time automating it would save.
- **The trade-off up front.** Before anything moves, the page shows the hours saved
  and the mistakes that would slip through, compared with people doing everything.

## Key result

> **With the safety rules, AI takes on 57% of the team's hours and serious mistakes
> drop by about a third. Automating the busiest work instead saves 74% of hours but
> makes 2.3 times as many serious mistakes.**

The numbers behind it, for one made-up team of 36 tasks and 2,032 hours of work a
month (seed 42):

| Approach | Automate / AI drafts / Keep human | Hours saved a month | Serious mistakes a month | Mistakes customers would see |
|---|---:|---:|---:|---:|
| People do everything | 0 / 0 / 36 | 0 (0%) | 20.1 | 38.5 |
| **With safety rules** (default) | 9 / 14 / 13 | 1,150 (56.6%) | **13.7** | 23.2 |
| Automate the busiest work | 16 / 13 / 7 | 1,497 (73.7%) | 31.2 | 64.0 |
| AI does everything | 36 / 0 / 0 | 1,930 (95.0%) | 102.5 | 179.0 |

A "serious mistake" is one that slips through on a task where a single mistake costs
money, breaks a contract, exposes data or loses trust (harm 4 or 5 out of 5).

It is not a lucky draw. Across 30 other made-up teams (seeds 1-30), the safety rules
saved 54% of hours on average with 15.2 serious mistakes a month, against 76% and 25.7
for automating the busiest work. The safety rules made fewer serious mistakes than
automating the busiest work in **29 of 30** teams, and fewer than people doing
everything in 24 of 30.

**Read this honestly.** The rules beat people working alone on serious mistakes
because an AI draft checked by a person catches more than a person working alone. That
depends on two assumptions: people get 2% of cases wrong, and a reviewer catches 85%
of AI mistakes. Both are sliders in the demo, so you can see where the advantage
disappears. The point is not the exact numbers. It is that the cost of each choice is
visible before anyone makes it.

## How the decision works

Each task gets four ratings from 0 to 100:

| Rating | Question it answers | Where it comes from |
|---|---|---|
| **Risk of a mistake** | How likely and how bad is an AI mistake? | How often the AI got it wrong in a small trial, read cautiously so a short trial doesn't look better than it is (60%), and how much harm one mistake does (40%) |
| **How often it happens** | Is there enough of it to matter? | Times a month, on a log scale (1 a month = 0, 5,000 = 100) |
| **Easy to undo** | If it goes wrong, can we fix it quickly? | Rated per task |
| **Customer impact** | Does the customer feel a mistake directly? | Rated per task |

Then, in this order:

1. **Safety rules first.** A person keeps the task if its risk is 75 or more, or if a
   mistake is hard to undo (below 30) *and* the customer feels it (60 or more).
2. **AI fit score.** The four ratings are blended with weights (risk 35%, customer
   impact 25%, easy to undo 20%, how often 20%). At 70 or more AI may do it alone; at
   45 or more AI drafts and a person approves; below 45 a person keeps it.
3. **Final check.** AI only works alone on things customers don't see (impact below
   50) and that are easy to undo (50 or more). Anything else drops to AI drafts.

The rules live in [`placement/policies/governed.json`](placement/policies/governed.json).
The comparison baseline, "automate the busiest work", is
[`volume_only.json`](placement/policies/volume_only.json): it looks only at how often a
task happens and has no safety rules.

**How the results are checked.** The sorting only sees the small trial, the way a real
team only sees its pilot. The results are then scored against each task's true error
rate, which the sorting never sees. A rule that trusted a lucky trial pays for it in
the results.

## Try the demo

Open the [live demo](https://mliemann.github.io/automate-or-keep-human/), or open
`docs/index.html` from this repository in any browser. It is one page with no server and
no network requests.

1. **Look at the sorting.** Click any task to read why it landed where it did.
2. **Check the cost.** Four boxes show team hours saved and mistakes that slip through,
   compared with people doing everything.
3. **Try it yourself.** Switch to "Busiest work first", turn the safety rules off, move
   the weights or the assumptions, and watch tasks move and mistakes rise or fall.

It follows your light or dark setting and has a toggle:

![Dark mode](docs/screenshots/demo-dark.png)

"Busiest work first" automates more, including work a person should own:

![Busiest work first](docs/screenshots/demo-busiest-first.png)

## Run it yourself

Requires Python 3.11 or newer. No packages are needed to run it; `pytest` and `ruff`
are only for the checks.

macOS or Linux:

```sh
python3 -m placement place      # every task, its verdict and its reasons
python3 -m placement compare    # the comparison table and the 30-team check
python3 -m placement demo       # rebuild docs/index.html
python3 -m pip install pytest ruff
python3 scripts/check.py        # lint, tests, demo up to date, privacy scan
```

Windows (PowerShell):

```powershell
py -m placement place
py -m placement compare
py -m placement demo
py -m pip install pytest ruff
py scripts\check.py
```

`python scripts/screenshots.py` rebuilds the screenshots with a local Chrome, Chromium
or Edge, after checking that the page sorts every task exactly as the Python code does.

## What's in the repository

| Path | What it is |
|---|---|
| `placement/generate.py` | The made-up task list and the generator (fixed seed 42). No data file is committed. |
| `placement/score.py` | The four ratings, the safety rules and the reasons, in plain words |
| `placement/outcomes.py` | Hours saved and mistakes that slip through, and the 30-team check |
| `placement/policies/` | The rules as reviewed JSON files |
| `placement/templates/demo.html` | The demo page; the same rules in JavaScript |
| `tests/` | Tests, including one that runs the page's JavaScript and checks it matches Python task by task, reason by reason |
| `tools/privacy_scan.py` | Privacy scan for files and the full git history |
| `docs/decisions.md` | The decisions behind the method, in a validated log format |

## Governance

Built under the rules of the
[Agent Governance Starter Kit](https://github.com/mliemann/agent-governance-starter-kit):

- **Privacy scan, 0 findings.** Every commit and the full history are scanned for
  personal data, secrets and a private terms list kept outside the repository. CI runs
  it on every change.
- **Tests pass on Windows, Linux and macOS.** CI runs the full check on all three.
- **A person approves what lands.** Work happens on branches. A change reaches `main`
  only after a person approves that specific pull request, and only as a fast-forward
  (no merge commits, no force-pushes).

## Releasing

Work happens in a private working repository. This public copy only receives
fast-forwards of its `main`, after a full-history privacy scan. See
[docs/releasing.md](docs/releasing.md).

## About

Built by a Customer Success leader who builds governed AI systems:
[marlonliemann.com](https://marlonliemann.com)

MIT licensed.
