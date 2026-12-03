"""Command-line entry point: `reasoning-probe run ...` and `reasoning-probe list`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .problems import SUPPORTED_LANGUAGES, load_problems
from .providers import ProviderError, make_provider
from .report import load_results, pass_rates, to_markdown, write_outputs
from .runner import TrialResult, run

DEFAULT_PROBLEMS = Path(__file__).resolve().parent / "data" / "reasoning.yaml"


def _load_dotenv() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv()


def _cmd_list(args: argparse.Namespace) -> int:
    for p in load_problems(args.problems):
        print(f"{p.id:<22} {p.category:<18} {p.grader['type']}")
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    _load_dotenv()
    problems = load_problems(args.problems)
    if args.only:
        wanted = set(args.only)
        problems = [p for p in problems if p.id in wanted]
        if not problems:
            print(f"No problems match {sorted(wanted)}", file=sys.stderr)
            return 2

    try:
        providers = [make_provider(m, problems, args.temperature, args.max_tokens) for m in args.models]
    except ProviderError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    def progress(r: TrialResult) -> None:
        mark = "PASS" if r.passed else "FAIL"
        print(f"[{mark}] {r.model:<24} {r.problem_id:<22} #{r.trial}  {r.reason}")

    results = run(providers, problems, args.lang, args.trials, on_result=None if args.quiet else progress)
    jsonl, md = write_outputs(results, args.out)

    print()
    for model, row in pass_rates(results).items():
        passed = sum(c[0] for c in row.values())
        total = sum(c[1] for c in row.values())
        print(f"{model:<30} {passed}/{total} ({passed / total:.0%})")
    print(f"\nReport: {md}\nRaw log: {jsonl}")
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    results = load_results(args.logs)
    md = to_markdown(results)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(md, encoding="utf-8")
        print(f"Report: {args.output}")
    else:
        print(md)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="reasoning-probe", description=__doc__)
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--problems", type=Path, default=DEFAULT_PROBLEMS, help="problem YAML file")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="show available problems").set_defaults(func=_cmd_list)

    p_run = sub.add_parser("run", help="ask the models and grade the answers")
    p_run.add_argument("-m", "--models", nargs="+", required=True, help="provider:model, e.g. mock:naive")
    p_run.add_argument("-l", "--lang", choices=SUPPORTED_LANGUAGES, default="ko")
    p_run.add_argument("-n", "--trials", type=int, default=3, help="repetitions per problem (default 3)")
    p_run.add_argument("--only", nargs="+", metavar="ID", help="run only these problem ids")
    p_run.add_argument("--temperature", type=float, default=None, help="omit to use the model default")
    p_run.add_argument("--max-tokens", type=int, default=16000, help="output budget, including hidden reasoning tokens")
    p_run.add_argument("-o", "--out", type=Path, default=Path("results"))
    p_run.add_argument("-q", "--quiet", action="store_true")
    p_run.set_defaults(func=_cmd_run)

    p_rep = sub.add_parser("report", help="rebuild a report from saved .jsonl logs, without calling any model")
    p_rep.add_argument("logs", nargs="+", type=Path, help="later files replace earlier ones per model and problem")
    p_rep.add_argument("-o", "--output", type=Path, help="write Markdown here instead of printing it")
    p_rep.set_defaults(func=_cmd_report)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if getattr(args, "trials", 1) < 1:
        print("error: --trials must be at least 1", file=sys.stderr)
        return 2
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
