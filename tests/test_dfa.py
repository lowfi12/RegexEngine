import pytest

from regex_engine.dfa import dfa_run, fullmatch_dfa


def test_long_text_mostcachehits():
    text = "ab" * 5000 + "abb"
    matched, dfa = dfa_run("(a|b)*abb", text)
    assert matched is True
    assert dfa.misses < 20
    assert dfa.hits > 9900


def testdeadstatestops():
    matched, dfa = dfa_run("ab", "x" * 1000)
    assert matched is False
    assert dfa.hits + dfa.misses == 1


def test_smallcacheclears_and_matches():
    text = "ab" * 50 + "abb"
    matched, dfa = dfa_run("(a|b)*abb", text, max_dfa_states=2)
    assert matched is True
    assert dfa.clears > 0


TINY = [
    ("(a|b)*abb", "babb"),
    ("(a+)+b", "a" * 30),
    ("a{2,4}", "aaa"),
]


@pytest.mark.parametrize("pattern, text", TINY)
def test_tiny_cache_agrees_with_normalcache(pattern, text):
    tiny, _ = dfa_run(pattern, text, max_dfa_states=1)
    assert tiny == fullmatch_dfa(pattern, text)
