import pytest

from reasoning_probe.graders import extract_answer, grade


@pytest.mark.parametrize(
    "response, expected",
    [
        ("blah\nANSWER: 9.9", "9.9"),
        ("ANSWER: wrong\nthinking again...\nANSWER: right", "right"),  # last one wins
        ("**ANSWER:** drive", "drive"),
        ("정답: 3", "3"),
        ("answer：strawberry", "strawberry"),  # full-width colon
        ("no final line here", None),
    ],
)
def test_extract_answer(response, expected):
    got = extract_answer(response)
    if expected is None:
        assert got is None
    else:
        assert got is not None and got.strip("* ") == expected


def test_number_exact():
    spec = {"type": "number", "expected": 9.9, "tolerance": 0}
    assert grade("ANSWER: 9.9", spec).passed
    assert not grade("ANSWER: 9.11", spec).passed


def test_number_tolerance():
    spec = {"type": "number", "expected": 238.2, "tolerance": 0.1}
    assert grade("ANSWER: 약 238.21리", spec).passed
    assert grade("ANSWER: 238,2", spec).passed  # decimal comma
    assert not grade("ANSWER: 23", spec).passed


def test_number_without_digits_fails():
    assert not grade("ANSWER: three", {"type": "number", "expected": 3}).passed


def test_exact_is_case_and_punctuation_insensitive():
    spec = {"type": "exact", "accept": ["strawberry", "스트로베리"]}
    assert grade("ANSWER: 'Strawberry'.", spec).passed
    assert grade("ANSWER: 스트로베리", spec).passed
    assert not grade("ANSWER: cherry", spec).passed


def test_choice():
    spec = {"type": "choice", "options": ["walk", "drive"], "expected": "drive"}
    assert grade("ANSWER: Drive", spec).passed
    assert not grade("ANSWER: walk", spec).passed
    assert not grade("ANSWER: walk or drive", spec).passed  # hedging is not an answer


def test_missing_answer_line():
    g = grade("I think it is 3", {"type": "number", "expected": 3})
    assert not g.passed and "ANSWER" in g.reason


def test_unknown_grader_type():
    with pytest.raises(ValueError):
        grade("ANSWER: x", {"type": "vibes"})
