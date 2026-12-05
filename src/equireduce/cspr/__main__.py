"""Command line: ``python -m equireduce.cspr reduce Foo.lean [options]``."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from equireduce.cspr.benchmark import run_benchmark
from equireduce.cspr.extract import DEFAULT_LEAN_TIMEOUT_SECONDS, default_lean_config
from equireduce.cspr.reduce import DEFAULT_MAX_EXPRESSION_OPS, ReduceOptions
from equireduce.cspr.report import OUTCOMES
from equireduce.cspr.verify import MODES, reduce_lean_file
from equireduce.errors import EquiReduceError


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m equireduce.cspr",
        description="Reduce Lean theorem statements with Lean-checked certificates.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    reduce = commands.add_parser(
        "reduce", help="reduce the theorems of one Lean file (it is never modified)"
    )
    reduce.add_argument("file", type=Path, help="the Lean file")
    reduce.add_argument("--mode", choices=MODES, default="reduce")
    reduce.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="where outputs are written (default: the directory of the file)",
    )
    reduce.add_argument("--namespace", default="ER", help="prefix of generated names")
    reduce.add_argument(
        "--theorem",
        action="append",
        dest="theorems",
        help="process only this theorem (full or last name); repeatable",
    )
    reduce.add_argument("--project-dir", type=Path, default=Path("lean"))
    reduce.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_LEAN_TIMEOUT_SECONDS,
        help="seconds per Lean compilation",
    )
    reduce.add_argument(
        "--max-expression-ops", type=int, default=DEFAULT_MAX_EXPRESSION_OPS
    )
    reduce.add_argument(
        "--no-metrics", action="store_true", help="skip the heartbeat measurement"
    )
    benchmark = commands.add_parser(
        "benchmark", help="run several files in several modes; write a summary table"
    )
    benchmark.add_argument("files", type=Path, nargs="+", help="Lean files")
    benchmark.add_argument("--modes", nargs="+", choices=MODES, default=list(MODES))
    benchmark.add_argument("--output-dir", type=Path, required=True)
    benchmark.add_argument("--namespace", default="ER")
    benchmark.add_argument("--project-dir", type=Path, default=Path("lean"))
    benchmark.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_LEAN_TIMEOUT_SECONDS,
        help="seconds per Lean compilation",
    )
    return parser


def _benchmark(arguments) -> int:
    config = replace(
        default_lean_config(arguments.project_dir), timeout_seconds=arguments.timeout
    )
    runs = run_benchmark(
        arguments.files,
        config,
        modes=arguments.modes,
        output_root=arguments.output_dir,
        namespace=arguments.namespace,
    )
    errors = sum(run.error is not None for run in runs)
    print(f"runs: {len(runs)}, file errors: {errors}")
    print(f"wrote {arguments.output_dir / 'benchmark.md'}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    if arguments.command == "benchmark":
        return _benchmark(arguments)
    config = replace(
        default_lean_config(arguments.project_dir), timeout_seconds=arguments.timeout
    )
    output_dir = arguments.output_dir or arguments.file.resolve().parent
    try:
        result = reduce_lean_file(
            arguments.file,
            config,
            output_dir=output_dir,
            options=ReduceOptions(max_expression_ops=arguments.max_expression_ops),
            namespace=arguments.namespace,
            mode=arguments.mode,
            theorems=arguments.theorems,
            measure=not arguments.no_metrics,
        )
    except (EquiReduceError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    counts = {status: 0 for status in OUTCOMES}
    for outcome in result.outcomes:
        counts[outcome.status] += 1
    for status, count in counts.items():
        print(f"{status}: {count}")
    for path in (result.reduced_path, result.check_path, *result.report_paths):
        if path is not None:
            print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
