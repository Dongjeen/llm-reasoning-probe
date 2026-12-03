import pytest

from reasoning_probe import jugs
from reasoning_probe.graders import grade

CAPS = [12, 7, 5]
SPEC = {"type": "jug_steps", "capacities": CAPS, "target": 6}
OPTIMAL = "fill 7, pour 7 5, empty 5, pour 7 5, fill 7, pour 7 5, empty 5, pour 7 5, fill 7, pour 7 5"


def test_bfs_finds_ten_move_optimum():
    solution = jugs.shortest_solution(CAPS, 6)
    assert solution is not None
    assert len(solution) == 10
    assert 6 in jugs.simulate(solution, CAPS)[-1]


def test_bfs_returns_none_when_impossible():
    # Only even volumes are reachable with 2 L and 4 L jugs.
    assert jugs.shortest_solution([4, 2], 3) is None


def test_pour_stops_when_destination_is_full():
    assert jugs.apply_move((0, 7, 3), ("pour", 1, 2), CAPS) == (0, 5, 5)


@pytest.mark.parametrize("text", ["pour 7 5", "pour 7->5", "pour 7 → 5", "pour 7 to 5"])
def test_parse_pour_variants(text):
    assert jugs.parse_moves(text, CAPS) == [("pour", 1, 2)]


@pytest.mark.parametrize("bad", ["fill 9", "pour 7 7", "drink 5", "pour 75"])
def test_parse_rejects_bad_moves(bad):
    with pytest.raises(jugs.InvalidMove):
        jugs.parse_moves(bad, CAPS)


def test_grade_optimal_solution_passes():
    g = grade(f"ANSWER: {OPTIMAL}", SPEC)
    assert g.passed, g.reason


def test_grade_valid_but_too_long_fails():
    longer = "fill 12, empty 12, " + OPTIMAL
    g = grade(f"ANSWER: {longer}", SPEC)
    assert not g.passed and "optimum is 10" in g.reason


def test_grade_wrong_end_state_fails():
    g = grade("ANSWER: fill 12, pour 12 7", SPEC)
    assert not g.passed and "no 6 L" in g.reason
