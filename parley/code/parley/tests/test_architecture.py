"""ADR-0003: the arena is one environment among others; core is pure."""

import ast
from pathlib import Path

PKG = Path(__file__).resolve().parents[1] / "parley"
IO_MODULES = {"sqlite3", "httpx", "anthropic", "requests", "socket", "smtplib", "imaplib", "urllib", "sqlalchemy"}


HIGHER_LAYERS = ("parley.knowledge", "parley.agents", "parley.envs", "parley.runtime", "parley.api")


def imported(path):
    tree = ast.parse(path.read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            yield node.module


def test_arena_client_and_play_only_imported_by_envs_arena():
    offenders = []
    for path in PKG.rglob("*.py"):
        if path == PKG / "envs" / "arena.py":
            continue
        offenders += [f"{path.name}: {m}" for m in imported(path) if m in ("arena_kit.client", "arena_kit.play")]
    assert not offenders, offenders


def test_core_imports_no_io_or_llm_modules():
    offenders = []
    for path in (PKG / "core").rglob("*.py"):
        offenders += [f"{path.name}: {m}" for m in imported(path) if m.split(".")[0] in IO_MODULES]
    assert not offenders, offenders


def test_core_does_not_import_other_layers():
    for path in (PKG / "core").rglob("*.py"):
        for m in imported(path):
            assert not m.startswith(
                ("parley.knowledge", "parley.agents", "parley.envs", "parley.runtime", "parley.api")
            )
