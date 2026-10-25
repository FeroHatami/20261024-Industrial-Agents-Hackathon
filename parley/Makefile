# Parley: one entry point for setup, checks and the demo. Run from the repo root.
PY := code/parley/.venv/bin/python
PIP := code/parley/.venv/bin/pip
RUFF := code/parley/.venv/bin/ruff
PORT ?= 8000

.PHONY: help setup test lint format check web-build seed demo dev smoke bench

help:
	@echo "make setup | test | lint | check | seed | demo | dev | bench | smoke"

setup:
	test -d code/parley/.venv || /opt/homebrew/bin/python3.12 -m venv code/parley/.venv || python3.12 -m venv code/parley/.venv
	$(PIP) install -q -e code/parley "pytest>=8" "ruff>=0.6" aiosmtpd pytest-asyncio
	@if [ -f code/web/package.json ]; then cd code/web && npm install --no-audit --no-fund; fi

test:
	cd code/parley && .venv/bin/python -m pytest -q

lint:
	cd code/parley && .venv/bin/ruff check . && .venv/bin/ruff format --check .

format:
	cd code/parley && .venv/bin/ruff check --fix . && .venv/bin/ruff format .

web-build:
	@if [ -f code/web/package.json ]; then cd code/web && npm run lint && npm run build; else echo "no web app yet"; fi

check: test lint web-build
