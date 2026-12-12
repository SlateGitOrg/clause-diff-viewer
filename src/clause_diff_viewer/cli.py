"""Command line interface: ``diff``, ``gen`` and ``bench``."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from . import bench
from .diffing import diff
from .report import render_json, render_markdown
from .synth import generate


def _read(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def _cmd_diff(args: argparse.Namespace) -> int:
    result = diff(_read(args.old), _read(args.new), tau=args.tau)
    sys.stdout.write(render_json(result) if args.json else render_markdown(result))
    return 0


def _cmd_gen(args: argparse.Namespace) -> int:
    pair = generate(args.seed)
    script = json.dumps(pair.script.to_dict(), indent=2, sort_keys=True) + "\n"
    if args.out is None:
        sys.stdout.write(script)
        return 0
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "old.md").write_text(pair.old_text, encoding="utf-8")
    (out / "new.md").write_text(pair.new_text, encoding="utf-8")
    (out / "edit_script.json").write_text(script, encoding="utf-8")
    sys.stdout.write(f"wrote old.md, new.md and edit_script.json for seed {args.seed} to {out}\n")
    return 0


def _cmd_bench(args: argparse.Namespace) -> int:
    totals = bench.run(range(1, args.seeds + 1))
    sys.stdout.write(f"Seeds 1-{args.seeds}\n\n{bench.render_table(totals)}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="clause-diff-viewer",
        description="Clause-level redlines for vendor terms and data processing addenda.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("diff", help="compare two agreements")
    p.add_argument("old")
    p.add_argument("new")
    p.add_argument("--json", action="store_true", help="emit JSON instead of Markdown")
    p.add_argument("--tau", type=float, default=0.35, help="match threshold (default 0.35)")
    p.set_defaults(func=_cmd_diff)

    p = sub.add_parser("gen", help="generate a synthetic version pair and its edit script")
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--out", help="directory for old.md, new.md and edit_script.json")
    p.set_defaults(func=_cmd_gen)

    p = sub.add_parser("bench", help="score recovery of planted edits against difflib")
    p.add_argument("--seeds", type=int, default=50, help="seeds 1..N (default 50)")
    p.set_defaults(func=_cmd_bench)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
