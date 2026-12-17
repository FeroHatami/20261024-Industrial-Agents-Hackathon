# Parley: one entry point for setup, checks and the demo. Run from the repo root.
PY := code/parley/.venv/bin/python
PIP := code/parley/.venv/bin/pip
RUFF := code/parley/.venv/bin/ruff
PORT ?= 8000

.PHONY: help setup test lint format check web-build e2e seed demo dev smoke bench

help:
	@echo "make setup | test | lint | check | seed | demo | dev | bench | smoke"

setup:
	test -d code/parley/.venv || /opt/homebrew/bin/python3.12 -m venv code/parley/.venv || python3.12 -m venv code/parley/.venv
	$(PIP) install -q -e "resources/tacto-arena-kit/starter-kit[anthropic,sim,mcp]" -e code/parley "pytest>=8" "ruff>=0.6" aiosmtpd pytest-asyncio
	@if [ -f code/web/package.json ]; then cd code/web && npm install --no-audit --no-fund && npx playwright install chromium; fi

test:
	cd code/parley && .venv/bin/python -m pytest -q

lint:
	cd code/parley && .venv/bin/ruff check . && .venv/bin/ruff format --check .

format:
	cd code/parley && .venv/bin/ruff check --fix . && .venv/bin/ruff format .

web-build:
	@if [ -f code/web/package.json ]; then cd code/web && npm run lint && npm test && npm run build; else echo "no web app yet"; fi

e2e:
	@if [ -f code/web/package.json ]; then cd code/web && npm run build && npx playwright test; fi

check: test lint web-build e2e

seed:
	cd code/parley && .venv/bin/python -m parley.cli seed

demo:
	@if [ -f code/web/package.json ] && [ ! -f code/web/dist/index.html ]; then cd code/web && npm run build; fi
	@(sleep 2 && open http://localhost:$(PORT) >/dev/null 2>&1 || true) &
	cd code/parley && .venv/bin/python -m parley.cli seed --if-empty
	cd code/parley && SIM_DEMO_DELAY_S=$${SIM_DEMO_DELAY_S:-1.5} .venv/bin/python -m parley.cli serve --port $(PORT)

bench:
	cd code/parley && .venv/bin/python -m parley.cli bench --env sim

smoke:
	cd code/parley && LLM_ENABLED=1 .venv/bin/python -m parley.cli smoke-llm

dev:
	@echo "API on :8000 (reload) and the web app on :5173"
	cd code/parley && (SIM_DEMO_DELAY_S=$${SIM_DEMO_DELAY_S:-1.5} .venv/bin/python -m parley.cli serve --port 8000 --reload &) ; cd code/web && npm run dev
