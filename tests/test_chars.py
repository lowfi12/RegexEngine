import pytest

from regex_engine.chars import char_matches

CASES = [
    ("a", "a", True),
    ("a", "b", False),
    ("dot", "a", True),
    ("dot", "d", True),
    (".", ".", True),
    (".", "a", False),
    ("dot", "\n", False),
    (("class", (("a", "z"),), False), "q", True),
    (("class", (("a", "z"),), False), "Q", False),
    (("class", (("a", "z"),), True), "Q", True),
    (("class", (("a", "z"),), True), "\n", True),
]


@pytest.mark.parametrize("node, ch, expected", CASES)
def test_char_matches(node, ch, expected):
    assert char_matches(node, ch) == expected
