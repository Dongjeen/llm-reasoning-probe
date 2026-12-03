"""Ask every model every problem N times and grade each response."""

from __future__ import annotations

import time
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass

from .graders import grade
from .problems import Problem
from .providers import Provider


@dataclass(frozen=True)
class TrialResult:
    model: str
    problem_id: str
    category: str
    lang: str
    trial: int
    passed: bool
    extracted: str | None
    reason: str
    latency_s: float
    response: str
    error: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def run(
    providers: Iterable[Provider],
    problems: list[Problem],
    lang: str,
    trials: int,
    on_result: Callable[[TrialResult], None] | None = None,
) -> list[TrialResult]:
    """Repeat each question `trials` times: one lucky answer says little, a pass rate says more."""
    results: list[TrialResult] = []
    for provider in providers:
        for problem in problems:
            prompt = problem.prompt(lang)
            for trial in range(1, trials + 1):
                start = time.perf_counter()
                try:
                    response = provider.ask(prompt)
                    error = None
                except Exception as exc:  # one failing call should not sink the whole run
                    response, error = "", f"{type(exc).__name__}: {exc}"
                latency = time.perf_counter() - start

                if error:
                    passed, extracted, reason = False, None, "request failed"
                else:
                    g = grade(response, problem.grader)
                    passed, extracted, reason = g.passed, g.extracted, g.reason

                result = TrialResult(
                    model=provider.name,
                    problem_id=problem.id,
                    category=problem.category,
                    lang=lang,
                    trial=trial,
                    passed=passed,
                    extracted=extracted,
                    reason=reason,
                    latency_s=round(latency, 3),
                    response=response,
                    error=error,
                )
                results.append(result)
                if on_result:
                    on_result(result)
    return results
