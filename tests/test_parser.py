import pytest

from regex_engine.parser import parse


def test_for_single_character():
    assert parse("a") == "a"

def test_for_dot():
    assert parse(".") == "dot"

def test_for_concat():
    assert parse("ab") == ("cat", "a", "b")

def test_for_empty():
    assert parse("") is None

def test_for_unsupported_raises():
    with pytest.raises(ValueError):
        parse("a*") #will add repetition later, for now it should raise error

def test_for_leftover():
    with pytest.raises(ValueError):
        parse("ab)")

def test_for_alternation():
    assert parse("a|b") == ("split", "a", "b")

def test_for_three_way_alternation():
    assert parse("a|b|c") == ("split", ("split", "a", "b"), "c")

def test_for_alternation_loossest():
    assert parse("ab|c")==("split", ("cat", "a", "b"), "c")

def test_for_group():
    assert parse("a(b|c)")==("cat","a",("split", "b", "c"))
#relook at these last 3 again
def test_for_nested_groups():
    assert parse("((a))") == "a"
def test_empty_branch():
    assert parse("a|")==("split", "a", None)
def test_for_unclosed_groups():
    with pytest.raises(ValueError):
        parse("(ab")