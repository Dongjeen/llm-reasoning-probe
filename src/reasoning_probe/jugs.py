"""Water-jug puzzle: a simulator to check a model's moves and a BFS solver for the optimum.

A state is a tuple of current volumes, one per jug, e.g. (0, 7, 0).
"""

from __future__ import annotations

import re
from collections import deque
from collections.abc import Iterator, Sequence

State = tuple[int, ...]
Move = tuple[str, int, int | None]  # ("fill", jug, None) / ("empty", jug, None) / ("pour", src, dst)

_MOVE_RE = re.compile(r"^(fill|empty)\s+(\d+)$|^pour\s+(\d+)\s*(?:->|→|to|\s)\s*(\d+)$", re.IGNORECASE)


class InvalidMove(ValueError):
    pass


def parse_moves(text: str, capacities: Sequence[int]) -> list[Move]:
    """Turn "fill 7, pour 7 5, empty 5" into moves addressed by jug index.

    Jugs are named by their capacity, which is how people (and LLMs) talk about them.
    """
    index_of = {cap: i for i, cap in enumerate(capacities)}

    def jug(name: str) -> int:
        cap = int(name)
        if cap not in index_of:
            raise InvalidMove(f"There is no {cap} L jug")
        return index_of[cap]

    moves: list[Move] = []
    for chunk in re.split(r"[,\n;]+", text):
        chunk = chunk.strip().strip(".").strip()
        if not chunk:
            continue
        m = _MOVE_RE.match(chunk)
        if not m:
            raise InvalidMove(f"Cannot parse move: '{chunk}'")
        if m.group(1):
            moves.append((m.group(1).lower(), jug(m.group(2)), None))
        else:
            src, dst = jug(m.group(3)), jug(m.group(4))
            if src == dst:
                raise InvalidMove(f"Cannot pour a jug into itself: '{chunk}'")
            moves.append(("pour", src, dst))
    return moves


def apply_move(state: State, move: Move, capacities: Sequence[int]) -> State:
    kind, a, b = move
    s = list(state)
    if kind == "fill":
        s[a] = capacities[a]
    elif kind == "empty":
        s[a] = 0
    else:
        assert b is not None
        amount = min(s[a], capacities[b] - s[b])
        s[a] -= amount
        s[b] += amount
    return tuple(s)


def simulate(moves: Sequence[Move], capacities: Sequence[int]) -> list[State]:
    """Return every state visited, starting from all-empty."""
    states: list[State] = [tuple(0 for _ in capacities)]
    for move in moves:
        states.append(apply_move(states[-1], move, capacities))
    return states


def _neighbours(state: State, capacities: Sequence[int]) -> Iterator[tuple[State, Move]]:
    n = len(capacities)
    for i in range(n):
        yield apply_move(state, ("fill", i, None), capacities), ("fill", i, None)
        yield apply_move(state, ("empty", i, None), capacities), ("empty", i, None)
        for j in range(n):
            if i != j:
                yield apply_move(state, ("pour", i, j), capacities), ("pour", i, j)


def shortest_solution(capacities: Sequence[int], target: int) -> list[Move] | None:
    """Breadth-first search: the first time we see `target` in any jug is the optimum."""
    start: State = tuple(0 for _ in capacities)
    queue: deque[tuple[State, list[Move]]] = deque([(start, [])])
    seen = {start}
    while queue:
        state, path = queue.popleft()
        if target in state:
            return path
        for nxt, move in _neighbours(state, capacities):
            if nxt not in seen:
                seen.add(nxt)
                queue.append((nxt, path + [move]))
    return None


def format_moves(moves: Sequence[Move], capacities: Sequence[int]) -> str:
    parts = []
    for kind, a, b in moves:
        if kind == "pour":
            assert b is not None
            parts.append(f"pour {capacities[a]} {capacities[b]}")
        else:
            parts.append(f"{kind} {capacities[a]}")
    return ", ".join(parts)
