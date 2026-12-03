"""Turn trial results into a JSONL log and a Markdown summary table."""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from .runner import TrialResult


def pass_rates(results: list[TrialResult]) -> dict[str, dict[str, tuple[int, int]]]:
    """model -> problem_id -> (passed, total)."""
    table: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for r in results:
        cell = table[r.model][r.problem_id]
        cell[0] += int(r.passed)
        cell[1] += 1
    return {m: {p: (c[0], c[1]) for p, c in row.items()} for m, row in table.items()}


def load_results(paths: list[str | Path]) -> list[TrialResult]:
    """Merge saved runs. If a later file has the same model and problem, it replaces the earlier trials.

    This lets you re-run one problem (say with a larger token budget) without paying for the rest again.
    """
    merged: dict[tuple[str, str], list[TrialResult]] = {}
    for path in paths:
        per_file: dict[tuple[str, str], list[TrialResult]] = defaultdict(list)
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = TrialResult(**json.loads(line))
                per_file[(r.model, r.problem_id)].append(r)
        merged.update(per_file)
    return [r for trials in merged.values() for r in trials]


def _cell(passed: int, total: int) -> str:
    mark = "✅" if passed == total else "❌" if passed == 0 else "⚠️"
    return f"{mark} {passed}/{total}"


def to_markdown(results: list[TrialResult]) -> str:
    rates = pass_rates(results)
    models = list(rates)
    problems = list(dict.fromkeys(r.problem_id for r in results))

    lines = [
        "# Reasoning probe results",
        "",
        f"- Generated: {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC}",
        f"- Language: {results[0].lang if results else '-'}",
        f"- Trials per problem: {max((r.trial for r in results), default=0)}",
        "",
        "| Problem | " + " | ".join(f"`{m}`" for m in models) + " |",
        "|---|" + "---|" * len(models),
    ]
    for pid in problems:
        lines.append(f"| {pid} | " + " | ".join(_cell(*rates[m].get(pid, (0, 0))) for m in models) + " |")

    totals = []
    for m in models:
        p = sum(c[0] for c in rates[m].values())
        t = sum(c[1] for c in rates[m].values())
        totals.append(f"**{p / t:.0%}**" if t else "-")
    lines.append("| **Overall** | " + " | ".join(totals) + " |")

    failures = [r for r in results if not r.passed]
    if failures:
        lines += ["", "## Failures", "", "| Model | Problem | Trial | Answer | Why |", "|---|---|---|---|---|"]
        for r in failures:
            answer = (r.extracted or "—").replace("|", "\\|")[:80]
            why = (r.error or r.reason).replace("|", "\\|")
            lines.append(f"| `{r.model}` | {r.problem_id} | {r.trial} | {answer} | {why} |")

    return "\n".join(lines) + "\n"


def write_outputs(results: list[TrialResult], out_dir: str | Path) -> tuple[Path, Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")

    jsonl = out / f"run-{stamp}.jsonl"
    with jsonl.open("w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r.to_dict(), ensure_ascii=False) + "\n")

    md = out / f"run-{stamp}.md"
    md.write_text(to_markdown(results), encoding="utf-8")
    return jsonl, md
