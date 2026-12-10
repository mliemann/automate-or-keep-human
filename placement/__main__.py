"""Command line: python -m placement <place|compare|demo|report> [--seed N]."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .demo import write_demo
from .generate import DEFAULT_SEED, generate_tasks
from .report import build_report
from .score import GOVERNED_POLICY, VOLUME_ONLY_POLICY, load_policy, place_all


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m placement", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_place = sub.add_parser("place", help="print every task's placement and reasons")
    p_place.add_argument("--policy", type=Path, default=GOVERNED_POLICY)
    sub.add_parser("compare", help="print the policy comparison and robustness check")
    p_demo = sub.add_parser("demo", help="write the static demo page")
    p_demo.add_argument("--out", type=Path, default=Path("docs") / "index.html")
    p_report = sub.add_parser("report", help="write the Markdown results report")
    p_report.add_argument("--out", type=Path, default=Path("out") / "results.md")
    for p in (p_place, sub.choices["compare"], p_demo, p_report):
        p.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = ap.parse_args(argv)

    if args.cmd == "place":
        for pl in place_all(generate_tasks(args.seed), load_policy(args.policy)):
            print(f"{pl.task.task_id}  {pl.label:<27}  {pl.task.name}")
            for reason in pl.reasons:
                print(f"      - {reason}")
    elif args.cmd == "compare":
        print(build_report(args.seed, load_policy(GOVERNED_POLICY),
                            load_policy(VOLUME_ONLY_POLICY), tasks_table=False))
    elif args.cmd == "demo":
        print(f"wrote {write_demo(args.out, args.seed)}")
    else:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        text = build_report(args.seed, load_policy(GOVERNED_POLICY), load_policy(VOLUME_ONLY_POLICY))
        args.out.write_bytes(text.encode("utf-8"))
        print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
