import sys

import pytest

from regex_engine.errors import CatastrophicBacktracking, MatchError
from regex_engine.naive import fullmatch_naive, naive_steps


def test_nested_plus_double_steps():
    steps = []
    for n in range(10, 16):
        matched, count = naive_steps("(a+)+b", "a" * n)
        assert matched is False
        steps.append(count)
    for before, after in zip(steps, steps[1:]):
        assert after / before > 1.9


def test_plain_star_growslinearly():
    matched, count = naive_steps("a*", "a" * 1000)
    assert matched is True
    assert count < 3 * 1000


def test_steplimitraise():
    with pytest.raises(CatastrophicBacktracking):
        fullmatch_naive("(a+)+b", "a" * 30, max_steps=10_000)


def test_verylongtext_matcherrorraises():
    # i got too silly :3
    with pytest.raises(MatchError):
        fullmatch_naive("a*", "a" * 50_000)


def testrecursionlimit():
    before = sys.getrecursionlimit()
    fullmatch_naive("a*", "a" * 1000)
    assert sys.getrecursionlimit() == before
