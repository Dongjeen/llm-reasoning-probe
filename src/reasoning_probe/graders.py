"""Grade a raw model response against a problem's grader spec."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Any

from . import jugs

_ANSWER_RE = re.compile(
    r"^\s*(?:\*\*)?\s*(?:ANSWER|정답|답)\s*[:：]\s*(.+?)\s*(?:\*\*)?\s*$",
    re.IGNORECASE | re.MULTILINE,
)
_NUMBER_RE = re.compile(r"-?\d+(?:[.,]\d+)?")


@dataclass(frozen=True)
class Grade:
    passed: bool
    extracted: str | None  # what we read as the model's answer
    reason: str


def extract_answer(response: str) -> str | None:
    """Take the *last* 'ANSWER: ...' line. Models sometimes restate the question's format earlier."""
    matches = _ANSWER_RE.findall(response)
    if not matches:
        return None
    return matches[-1].strip().strip("`").strip()


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower()
    return re.sub(r"[\s'\"`.,!?()\[\]*]+", "", text)


def _grade_number(answer: str, spec: dict[str, Any]) -> Grade:
    numbers = _NUMBER_RE.findall(answer)
    if not numbers:
        return Grade(False, answer, "no number in answer")
    value = float(numbers[0].replace(",", "."))
    expected = float(spec["expected"])
    tolerance = float(spec.get("tolerance", 0))
    ok = abs(value - expected) <= tolerance + 1e-9
    return Grade(ok, answer, f"got {value:g}, expected {expected:g}" + ("" if ok else f" (±{tolerance:g})"))


def _grade_exact(answer: str, spec: dict[str, Any]) -> Grade:
    accepted = {_normalize(a) for a in spec["accept"]}
    ok = _normalize(answer) in accepted
    return Grade(ok, answer, "match" if ok else f"expected one of {sorted(spec['accept'])}")


def _grade_choice(answer: str, spec: dict[str, Any]) -> Grade:
    norm = _normalize(answer)
    hits = [opt for opt in spec["options"] if _normalize(opt) in norm]
    if len(hits) != 1:
        return Grade(False, answer, f"expected exactly one of {spec['options']}, found {hits or 'none'}")
    ok = hits[0] == spec["expected"]
    return Grade(ok, answer, f"chose {hits[0]}" + ("" if ok else f", expected {spec['expected']}"))


def _grade_jug_steps(answer: str, spec: dict[str, Any]) -> Grade:
    capacities = list(spec["capacities"])
    target = int(spec["target"])
    try:
        moves = jugs.parse_moves(answer, capacities)
    except jugs.InvalidMove as exc:
        return Grade(False, answer, str(exc))
    if not moves:
        return Grade(False, answer, "no moves given")

    states = jugs.simulate(moves, capacities)
    if target not in states[-1]:
        return Grade(False, answer, f"final state {states[-1]} has no {target} L")

    optimal = jugs.shortest_solution(capacities, target)
    assert optimal is not None, "grader spec has no solution"
    if len(moves) > len(optimal):
        return Grade(False, answer, f"valid but {len(moves)} moves; optimum is {len(optimal)}")
    return Grade(True, answer, f"valid and optimal ({len(moves)} moves)")


_GRADERS = {
    "number": _grade_number,
    "exact": _grade_exact,
    "choice": _grade_choice,
    "jug_steps": _grade_jug_steps,
}


def grade(response: str, spec: dict[str, Any]) -> Grade:
    kind = spec.get("type")
    if kind not in _GRADERS:
        raise ValueError(f"Unknown grader type: {kind!r}")
    answer = extract_answer(response)
    if answer is None:
        return Grade(False, None, "no 'ANSWER:' line in response")
    return _GRADERS[kind](answer, spec)
