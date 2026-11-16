import pytest

from regex_engine.errors import MatchError
from regex_engine.nfa import NFABuilder, compile_nfa

GRAPHS = [
    ("a", [[("a", 1)], []]),
    ("", [[(None, 1)], []]),
    ("ab", [[("a", 2)], [], [("b", 1)]]),
    ("a|b", [[("a", 1), ("b", 1)], []]),
    ("a*", [[(None, 2)], [], [("a", 2), (None, 1)]]),
    (".", [[("dot", 1)], []]),
]


@pytest.mark.parametrize("pattern, expected", GRAPHS)
def test_graph_shape(pattern, expected):
    edges, start, end = compile_nfa(pattern)
    assert (start, end) == (0, 1)
    assert edges == expected


def test_counted_repeat_builds_copies():
    edges, start, end = compile_nfa("a{3}")
    assert len(edges) == 4


def test_state_limit_raises():
    with pytest.raises(MatchError):
        compile_nfa("(a{1000}){1000}")


def test_undesugared_repeat_is_a_bug():
    builder = NFABuilder()
    start = builder.new_state()
    end = builder.new_state()
    with pytest.raises(AssertionError):
        builder.build(("repeat", "a", 2, 3), start, end)
