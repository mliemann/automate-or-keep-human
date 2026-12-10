#!/usr/bin/env python3
"""Rebuild docs/screenshots/*.png from docs/index.html with a headless Chromium browser.

    python scripts/screenshots.py [--browser PATH]

Finds Chrome, Chromium or Edge on Windows, macOS or Linux (or use --browser /
the BROWSER_BIN env var). Before each screenshot it checks that the page placed
every task exactly as the Python library does, so a screenshot never shows a
result the library disagrees with.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from placement.generate import generate_tasks  # noqa: E402
from placement.score import GOVERNED_POLICY, VOLUME_ONLY_POLICY, load_policy, place_all  # noqa: E402

CANDIDATES = [
    "chrome", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "msedge",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
]
SHOTS = [
    ("governed", "light", "demo-light.png"),
    ("governed", "dark", "demo-dark.png"),
    ("volume_only", "light", "demo-busiest-first.png"),
]
POLICIES = {"governed": GOVERNED_POLICY, "volume_only": VOLUME_ONLY_POLICY}


def find_browser(explicit: str | None) -> str:
    for c in [explicit, os.environ.get("BROWSER_BIN"), *CANDIDATES]:
        if not c:
            continue
        found = shutil.which(c) or (c if Path(c).is_file() else None)
        if found:
            return found
    raise SystemExit("no Chromium-family browser found; pass --browser PATH")


def headless(browser: str, profile: Path, *args: str) -> str:
    cmd = [browser, "--headless=new", "--disable-gpu", "--no-first-run", "--no-sandbox",
           "--hide-scrollbars", f"--user-data-dir={profile}", "--force-device-scale-factor=1",
           "--force-color-profile=srgb", "--force-prefers-reduced-motion", *args]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=120, check=True).stdout


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--browser")
    args = ap.parse_args()
    browser = find_browser(args.browser)
    page = (ROOT / "docs" / "index.html").resolve()
    if not page.is_file():
        raise SystemExit("docs/index.html missing: run python -m placement demo")
    out_dir = ROOT / "docs" / "screenshots"
    out_dir.mkdir(parents=True, exist_ok=True)
    tasks = generate_tasks()
    with tempfile.TemporaryDirectory() as tmp:
        profile = Path(tmp)
        for preset, theme, name in SHOTS:
            expected = "".join(p.placement[0] for p in place_all(tasks, load_policy(POLICIES[preset])))
            url = page.as_uri() + f"#preset={preset}&theme={theme}"
            dom = headless(browser, profile, "--virtual-time-budget=3000", "--dump-dom", url)
            m = re.search(r'<body[^>]*data-placements="([adh]+)"', dom)
            if not m or m.group(1) != expected:
                raise SystemExit(f"{preset}: page placements {m and m.group(1)} != python {expected}")
            headless(browser, profile, "--virtual-time-budget=3000", "--window-size=1440,3300",
                     f"--screenshot={out_dir / name}", url)
            print(f"{preset}/{theme}: placements match python -> docs/screenshots/{name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
