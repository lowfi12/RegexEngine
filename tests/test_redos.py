import pytest

from regex_engine.chars import char_matches
from regex_engine.parser import parse
from regex_engine.redos import atoms_overlap, nullable, shared_start


@pytest.mark.parametrize(
    "pattern, expected",
    [
        ("a", False),
        ("a*", True),
        ("a?", True),
        ("a+", False),
        ("(a*)+", True),
        ("a|b*", True),
        ("ab*", False),
        ("a*b*", True),
        ("^$", True),
        ("a{0,3}", True),
        ("a{2,3}", False),
        ("[a-z]*", True),
        (".", False),
    ],
)
def test_nullable(pattern, expected):
    assert nullable(parse(pattern)) == expected


ATOMS = [
    "a",
    "b",
    "\n",
    "dot",
    parse("[a-z]"),
    parse("[^a-z]"),
    parse("[0-9]"),
    parse(r"\d"),
    parse(r"\D"),
    parse(r"\w"),
    parse(r"\W"),
    parse(r"\s"),
    parse(r"\S"),
    parse("[^\n]"),
    parse("[b-d]"),
    parse("[^a]"),
]
SAMPLE = [chr(i) for i in range(300)]


@pytest.mark.parametrize("a", ATOMS)
@pytest.mark.parametrize("b", ATOMS)
def test_atoms_overlap_agrees_with_brute_force(a, b):
    brute = any(char_matches(a, ch) and char_matches(b, ch) for ch in SAMPLE)
    assert atoms_overlap(a, b) == brute


@pytest.mark.parametrize(
    "left, right, expected",
    [
        ("a", "a", True),
        ("a", "b", False),
        ("a", "ab", True),
        ("x*a", "b", False),
        ("x*a", "xb", True),
        ("x*a", "a", True),
        (r"\d", r"\w", True),
        (r"\d", "[a-z]", False),
        ("^a", "a", True),
        ("(ab|c)", "cd", True),
        ("(ab|c)", "d", False),
        (".", "\n", False),
        ("[^a]", "a", False),
    ],
)
def test_shared_start(left, right, expected):
    assert shared_start(parse(left), parse(right)) == expected