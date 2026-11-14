import pytest

from regex_engine.backtrack import fullmatch_backtrack

CASES = [
    ("a", "a", True),
    ("a", "b", False),
    ("a", "", False),
    ("", "", True),
    ("", "a", False),
    (".", "x", True),
    (".", "", False),
    ("ab", "ab", True),
    ("ab", "a", False),
    ("ab", "abc", False),
    ("a|b", "b", True),
    ("a|b", "c", False),
    ("ab|cd", "cd", True),
    ("a(b|c)d", "acd", True),
    ("a*", "", True),
    ("a*", "aaaa", True),
    ("a*", "aab", False),
    ("a+", "", False),
    ("a+", "aaa", True),
    ("a?", "", True),
    ("a?", "aa", False),
    ("a{2,3}", "a", False),
    ("a{2,3}", "aaa", True),
    ("a{2,3}", "aaaa", False),
    ("a{2,}", "aaaaa", True),
    ("a*b", "aaab", True),
    ("a*a", "aaa", True),
    ("(ab)*", "ababab", True),
    ("(ab)*", "aba", False),
    ("(a|b)*c", "abbac", True),
    (r"a\.b", "a.b", True),
    (r"a\.b", "axb", False),
    (".*x.*", "abxcd", True),
]


@pytest.mark.parametrize("pattern, text, expected", CASES)
def test_fullmatch_backtrack(pattern, text, expected):
    assert fullmatch_backtrack(pattern, text) == expected
