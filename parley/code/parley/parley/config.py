"""Paths and environment settings in one place."""

import os
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]  # code/parley
REPO = PROJECT.parents[1]
DATA = REPO / "resources" / "tacto-arena-kit" / "data"
VAR = Path(os.environ.get("PARLEY_VAR", PROJECT / "var"))
CASES_DIR = VAR / "cases"
BENCH_DIR = VAR / "bench"
RUNS_DIR = VAR / "runs"
MAIL_DIR = VAR / "mail"
DB_PATH = VAR / "parley.db"
WEB_DIST = REPO / "code" / "web" / "dist"


def load_env(path=PROJECT / ".env"):
    """KEY=VALUE lines from .env; real environment variables win (never committed)."""
    p = Path(path)
    if p.is_file():
        for line in p.read_text().splitlines():
            key, sep, value = line.partition("=")
            value = value.strip().strip("\"'")
            if sep and value and not key.strip().startswith("#"):
                os.environ.setdefault(key.strip(), value)


def env_flag(name, default=False):
    v = os.environ.get(name)
    return default if v is None else v.strip().lower() in ("1", "true", "yes", "on")
