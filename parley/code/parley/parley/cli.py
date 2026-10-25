"""`parley` command line. Subcommands are added milestone by milestone (cases, dossier, bench, db, serve, ...)."""

import argparse
import sys

from . import __version__


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="parley", description="Parley: agentic procurement negotiation.")
    ap.add_argument("--version", action="version", version=f"parley {__version__}")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("arena", help="play cases against the hosted arena (regression only); see `parley arena -h`")
    return ap


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "arena":
        from .envs.arena import main as arena_main

        return arena_main(argv[1:])
    ap = build_parser()
    args = ap.parse_args(argv)
    if not args.cmd:
        ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
