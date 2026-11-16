import pytest

from regex_engine.desugar import desugar
from regex_engine.parser import parse

INF = float("inf")
OPT_A = ("split", "a", None)


CASES = [
    ("a", "a"),
    ("a*", ("repeat", "a", 0, INF)),
    ("a+", ("cat", "a", ("repeat", "a", 0, INF))),
    ("a?", OPT_A),
    ("a{0}", None),
    ("a{3}", ("cat", "a", ("cat", "a", "a"))),
    ("a{2,}", ("cat", "a", ("cat", "a", ("repeat", "a", 0, INF)))),
    ("a{2,4}", ("cat", ("cat", "a", "a"), ("cat", OPT_A, OPT_A))),
    ("(a?)*", ("repeat", OPT_A, 0, INF)),
    ("ab|c", ("split", ("cat", "a", "b"), "c")),
]


@pytest.mark.parametrize("pattern, expected", CASES)
def test_desugar(pattern, expected):
    assert desugar(parse(pattern)) == expected


def only_stars(node):
    match node:
        case None | str():
            return True
        case ("cat", left, right) | ("split", left, right):
            return only_stars(left) and only_stars(right)
        case ("repeat", sub, 0, rmax) if rmax == INF:
            return only_stars(sub)
        case _:
            return False


@pytest.mark.parametrize("pattern", ["a{2,5}", "(a{1,3}b?){2,}", "((a+)+)?"])
def test_only_stars_left(pattern):
    assert only_stars(desugar(parse(pattern)))


def test_big_count_stays_shallow():
    node = desugar(parse("a{1000}"))
    depth = 0
    while isinstance(node, tuple):
        node = node[1]
        depth += 1
    assert depth < 20
