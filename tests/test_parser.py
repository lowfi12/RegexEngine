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