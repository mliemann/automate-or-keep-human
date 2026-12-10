# Optional convenience wrapper; `python scripts/check.py` works everywhere without make.
PY ?= python

.PHONY: check demo hooks screenshots
check:
	$(PY) scripts/check.py
demo:
	$(PY) -m placement demo
screenshots:
	$(PY) scripts/screenshots.py
hooks:
	$(PY) tools/install_git_hooks.py
