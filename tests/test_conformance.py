import re

import pytest

from regex_engine.backtrack import fullmatch_backtrack, search_backtrack
from regex_engine.dfa import fullmatch_dfa, search_dfa
from regex_engine.errors import MatchError
from regex_engine.naive import fullmatch_naive, search_naive
from regex_engine.nfa import fullmatch_nfa, search_nfa

ENGINES = {
    "backtrack": fullmatch_backtrack,
    "naive": fullmatch_naive,
    "nfa": fullmatch_nfa,
    "dfa": fullmatch_dfa,
}

CASES = [
    # empty and literal match cases,
    ("", "", True),
    ("a", "a", True),
    ("abc", "abc", True),
    ("", "a", False),
    ("a", "b", False),
    ("a", "", False),
    ("a", "aa", False),
    ("abc", "abd", False),
    ("abc", "xabc", False),
    # dot
    (".", "a", True),
    (".", ".", True),
    ("a.c", "a.c", True),
    ("...", "xyz", True),
    ("a.c", "abc", True),
    (".", "", False),
    ("a.c", "ac", False),
    ("a.c", "abdc", False),
    ("...", "xy", False),
    (".", "\n", False),
    ("a.c", "a\nc", False),
    # alternation
    ("a|b", "a", True),
    ("a|b", "b", True),
    ("a|b", "c", False),
    ("a|b", "ab", False),
    ("ab|cd", "ab", True),
    ("ab|cd", "cd", True),
    ("ab|cd", "ad", False),
    ("a|b|c", "c", True),
    ("a|ab", "ab", True),
    ("ab|a", "a", True),
    ("a|", "", True),
    ("a|", "a", True),
    ("|a", "", True),
    ("a||b", "", True),
    # groups
    ("(a)", "a", True),
    ("((a))", "a", True),
    ("()", "", True),
    ("()", "a", False),
    ("a(b|c)d", "abd", True),
    ("a(b|c)d", "acd", True),
    ("a(b|c)d", "aad", False),
    ("(a|b)(c|d)", "bd", True),
    ("(a|b)(c|d)", "bb", False),
    ("(ab)(cd)", "abcd", True),
    # star
    ("a*", "", True),
    ("a*", "a", True),
    ("a*", "aaaa", True),
    ("a*", "aab", False),
    ("a*", "b", False),
    ("a*b", "b", True),
    ("a*b", "aaab", True),
    ("a*b", "aaa", False),
    ("ba*", "baaa", True),
    ("a*a", "aaa", True),
    ("a*a", "", False),
    ("a*b*", "aabb", True),
    ("a*b*", "ba", False),
    (".*", "", True),
    (".*", "anything", True),
    (".*x", "abcx", True),
    (".*x", "abc", False),
    (".*x.*", "abxcd", True),
    # plus
    ("a+", "", False),
    ("a+", "a", True),
    ("a+", "aaa", True),
    ("a+b", "b", False),
    ("a+b", "aab", True),
    ("a+a", "a", False),
    ("a+a", "aa", True),
    # question mark
    ("a?", "", True),
    ("a?", "a", True),
    ("a?", "aa", False),
    ("ab?c", "ac", True),
    ("ab?c", "abc", True),
    ("ab?c", "abbc", False),
    ("a?a", "a", True),
    ("a?a?a", "a", True),
    # counted repetition
    ("a{3}", "aaa", True),
    ("a{3}", "aa", False),
    ("a{3}", "aaaa", False),
    ("a{0}", "", True),
    ("a{0}b", "b", True),
    ("a{2,3}", "a", False),
    ("a{2,3}", "aa", True),
    ("a{2,3}", "aaa", True),
    ("a{2,3}", "aaaa", False),
    ("a{2,}", "a", False),
    ("a{2,}", "aaaaaa", True),
    ("a{0,1}", "", True),
    (".{3}", "abc", True),
    ("(ab){2}", "abab", True),
    ("(ab){2}", "ab", False),
    ("(a|b){3}", "aba", True),
    # repeated groups
    ("(ab)*", "", True),
    ("(ab)*", "ababab", True),
    ("(ab)*", "aba", False),
    ("(ab)+", "", False),
    ("(a|b)*", "abbaab", True),
    ("(a|b)*c", "abbac", True),
    ("(a|b)*c", "abbad", False),
    ("(a|bc)*", "abcbca", True),
    ("(a|bc)*", "abcb", False),
    ("()*", "", True),
    ("(a*)*", "aaa", True),
    ("(a*)*", "aab", False),
    ("(a*)+", "", True),
    ("(a?)*", "aa", True),
    ("(a+)+", "aaaa", True),
    ("(a+)+b", "aaaab", True),
    ("(a+)+b", "aaaa", False),
    # zero length
    ("(a?){3}", "", True),
    ("(a?){3}", "aaaa", False),
    ("(|a)*b", "aab", True),
    # backtracking
    ("(a|ab)(c|bcd)", "abcd", True),
    ("(a|ab)c", "abc", True),
    ("(ab|a)bc", "abc", True),
    ("a*ab", "aaab", True),
    ("(a*)(a*)a", "aaa", True),
    ("(a|b)*abb", "babb", True),
    ("(a|b)*abb", "abab", False),
    # escapes
    (r"\.", ".", True),
    (r"\.", "a", False),
    (r"a\.b", "a.b", True),
    (r"a\.b", "axb", False),
    (r"\*", "*", True),
    (r"a\*", "aaa", False),
    (r"\+", "+", True),
    (r"\?", "?", True),
    (r"\(a\)", "(a)", True),
    (r"\(a\)", "a", False),
    (r"a\|b", "a|b", True),
    (r"a\|b", "a", False),
    (r"\\", "\\", True),
    (r"\[", "[", True),
    (r"\{", "{", True),
    (r"\.*", "...", True),
    (r"\.*", "ab", False),
    # character classes
    ("[abc]", "b", True),
    ("[abc]", "d", False),
    ("[a-z]", "Q", False),
    ("[a-z0-9]+", "abc123", True),
    ("[^abc]", "d", True),
    ("[^abc]", "a", False),
    ("[^a]", "\n", True),
    ("[.]", "a", False),
    ("[-a]", "-", True),
    (r"[\]]", "]", True),
    ("[ab]*c", "abbac", True),
    # shorthand classes
    (r"\d", "7", True),
    (r"\D", "a", True),
    (r"\d+", "2026", True),
    (r"\w+", "a_Z9", True),
    (r"\w", "-", False),
    (r"\W", "-", True),
    (r"\s", "\n", True),
    (r"\S", " ", False),
    (r"[\d_]+", "1_2", True),
    (r"(\w+\s?)*", "two words", True),
    # long input
    ("a*", "a" * 1001, True),
    ("a{2,}", "a" * 1500, True),
    ("(a|b)*", "ab" * 600, True),
    ("(a*)*", "a" * 1200, True),
    # anchors
    ("^a$", "a", True),
    ("a$", "a\n", False),
    ("a$\n", "a\n", True),
    ("a^", "a", False),
    ("(^a|b)+", "ab", True),
    ("(^a|b)+", "ba", False),
]


@pytest.mark.parametrize("engine", ENGINES.values(), ids=ENGINES.keys())
@pytest.mark.parametrize("pattern, text, expected", CASES)
def test_engine(engine, pattern, text, expected):
    assert engine(pattern, text) == expected


@pytest.mark.parametrize("pattern, text, expected", CASES)
def test_case_agrees_with_re(pattern, text, expected):
    assert (re.fullmatch(pattern, text) is not None) == expected


DEEP_ENGINES = {
    "backtrack": fullmatch_backtrack,
    "nfa": fullmatch_nfa,
    "dfa": fullmatch_dfa,
}


@pytest.mark.parametrize("engine", DEEP_ENGINES.values(), ids=DEEP_ENGINES.keys())
def test_very_long_pattern_raises_match_error(engine):
    with pytest.raises(MatchError):
        engine("a" * 1500, "a" * 1500)


def test_naive_handles_very_long_pattern():
    assert fullmatch_naive("a" * 1500, "a" * 1500) is True


SEARCHERS = {
    "backtrack": search_backtrack,
    "naive": search_naive,
    "nfa": search_nfa,
    "dfa": search_dfa,
}

SEARCH_CASES = [
    ("ab", "xaby", True),
    ("ab", "xayb", False),
    ("", "", True),
    ("", "abc", True),
    ("a+", "bbbab", True),
    ("^a", "ab", True),
    ("^a", "ba", False),
    ("a$", "ba", True),
    ("a$", "ab", False),
    ("a$", "ba\n", True),
    ("a$", "ba\n\n", False),
    ("^$", "", True),
    ("^$", "\n", True),
    ("^ab$", "xab", False),
    (r"\d+", "abc 2026", True),
    (r"\d+", "abc", False),
    ("[^a]", "aaa", False),
    ("[^a]", "aab", True),
    ("a.c", "xxa\ncxx", False),
    ("(a|b)*c", "zzzc", True),
    ("x*", "abc", True),
]


@pytest.mark.parametrize("engine", SEARCHERS.values(), ids=SEARCHERS.keys())
@pytest.mark.parametrize("pattern, text, expected", SEARCH_CASES)
def test_search(engine, pattern, text, expected):
    assert engine(pattern, text) == expected


@pytest.mark.parametrize("pattern, text, expected", SEARCH_CASES)
def test_search_case_agrees_with_re(pattern, text, expected):
    assert (re.search(pattern, text) is not None) == expected
