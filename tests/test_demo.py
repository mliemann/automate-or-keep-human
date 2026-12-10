"""The browser demo must place every task exactly as the Python library does."""

import json
import random
import re
import shutil
import subprocess
from dataclasses import asdict

import pytest

from placement.demo import PLACEHOLDER, TEMPLATE, build_demo_html, lab_data
from placement.generate import generate_tasks
from placement.outcomes import ASSUMPTIONS, evaluate
from placement.score import DIMENSIONS, VOLUME_ONLY_POLICY, Policy, load_policy, place_all

NODE = shutil.which("node")


def test_page_is_self_contained():
    html = build_demo_html()
    assert PLACEHOLDER not in html
    external = set(re.findall(r"""(?:src|href)=["'](https?://[^"']+)""", html))
    assert external <= {"https://marlonliemann.com"}
    assert "fetch(" not in html and "XMLHttpRequest" not in html
    assert "synthetic" in html.lower() or "made up" in html.lower()


def _core() -> str:
    text = TEMPLATE.read_text(encoding="utf-8")
    return text.split("// --- core:start", 1)[1].split("\n", 1)[1].split("// --- core:end", 1)[0]


def _policies():
    rng = random.Random(7)
    out = [load_policy(), load_policy(VOLUME_ONLY_POLICY)]
    gov = load_policy()
    for i in range(8):
        weights = {d: rng.randint(0, 50) for d in DIMENSIONS}
        weights["risk"] += 1
        hi = rng.randint(30, 95)
        on = i % 2 == 0
        out.append(Policy(
            f"random{i}", {k: float(v) for k, v in weights.items()}, float(hi),
            float(rng.randint(0, hi)),
            *(getattr(gov, k) if on else None for k in (
                "keep_human_risk_min", "irreversible_below", "irreversible_impact_min",
                "autopilot_impact_max", "autopilot_reversibility_min")),
        ))
    return out


@pytest.mark.skipif(NODE is None, reason="node not installed")
def test_javascript_matches_python(tmp_path):
    tasks = generate_tasks()
    policies = _policies()
    lab = lab_data(tasks, 42)
    script = ("globalThis.__LAB__ = " + json.dumps(lab) + ";\n" + _core() +
              "\nconst POLS = " + json.dumps([asdict(p) for p in policies]) + ";\n" +
              "const out = POLS.map(p => { const pl = TASKS.map(t => place(t, p));\n"
              "  return { placements: pl.map(x => x.placement), reasons: pl.map(x => x.reasons),\n"
              "    readiness: pl.map(x => x.r),\n"
              "    outcome: evaluate(TASKS, pl.map(x => x.placement), LAB.assumptions, p.name) }; });\n"
              "console.log(JSON.stringify(out));\n")
    path = tmp_path / "core.js"
    path.write_text(script, encoding="utf-8")
    res = subprocess.run([NODE, str(path)], capture_output=True, text=True, check=True)
    js = json.loads(res.stdout)
    for pol, got in zip(policies, js, strict=True):
        placed = place_all(tasks, pol)
        assert got["placements"] == [p.placement for p in placed], pol.name
        assert got["reasons"] == [p.reasons for p in placed], pol.name
        assert got["readiness"] == [p.readiness for p in placed], pol.name
        o = evaluate(tasks, [p.placement for p in placed], pol.name)
        assert got["outcome"]["serious"] == pytest.approx(o.serious, abs=1e-9)
        assert got["outcome"]["hours_freed"] == pytest.approx(o.hours_freed, abs=1e-9)
    assert lab["assumptions"] == ASSUMPTIONS
