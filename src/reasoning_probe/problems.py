"""Load problem definitions from YAML."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

# Appended to every prompt so that graders know where to look for the answer.
ANSWER_INSTRUCTION = {
    "ko": "\n\n풀이를 자유롭게 쓴 뒤, 마지막 줄에는 반드시 'ANSWER: <답>' 형식으로 답만 적어라.",
    "en": "\n\nReason freely, then put only the final answer on the last line as 'ANSWER: <answer>'.",
}

SUPPORTED_LANGUAGES = tuple(ANSWER_INSTRUCTION)


@dataclass(frozen=True)
class Problem:
    id: str
    category: str
    prompts: dict[str, str]
    grader: dict[str, Any] = field(default_factory=dict)

    def prompt(self, lang: str) -> str:
        if lang not in self.prompts:
            raise KeyError(f"Problem '{self.id}' has no prompt for language '{lang}'")
        return self.prompts[lang].strip() + ANSWER_INSTRUCTION[lang]


def load_problems(path: str | Path) -> list[Problem]:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError(f"{path}: expected a list of problems")

    problems: list[Problem] = []
    seen: set[str] = set()
    for item in raw:
        pid = item["id"]
        if pid in seen:
            raise ValueError(f"{path}: duplicate problem id '{pid}'")
        seen.add(pid)
        problems.append(
            Problem(
                id=pid,
                category=item.get("category", "general"),
                prompts=dict(item["prompt"]),
                grader=dict(item["grader"]),
            )
        )
    return problems
