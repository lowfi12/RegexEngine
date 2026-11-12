import pytest

from regex_engine.parser import ParseError, parse


def test_for_single_character():
    assert parse("a") == "a"


def test_for_dot():
    assert parse(".") == "dot"


def test_for_concat():
    assert parse("ab") == ("cat", "a", "b")


def test_for_empty():
    assert parse("") is None


def test_for_leftover():
    with pytest.raises(ValueError):
        parse("ab)")


def test_for_alternation():
    assert parse("a|b") == ("split", "a", "b")


def test_for_three_way_alternation():
    assert parse("a|b|c") == ("split", ("split", "a", "b"), "c")


def test_for_alternation_loossest():
    assert parse("ab|c") == ("split", ("cat", "a", "b"), "c")


def test_for_group():
    assert parse("a(b|c)") == ("cat", "a", ("split", "b", "c"))


# relook at these last 3 again
def test_for_nested_groups():
    assert parse("((a))") == "a"


def test_empty_branch():
    assert parse("a|") == ("split", "a", None)


def test_for_unclosed_groups():
    with pytest.raises(ValueError):
        parse("(ab")


def test_for_star():
    assert parse("a*") == ("repeat", "a", 0, float("inf"))


def test_for_plus():
    assert parse("a+") == ("repeat", "a", 1, float("inf"))


def test_for_range_count():
    assert parse("a{2,5}") == ("repeat", "a", 2, 5)


def test_for_exact_count():
    assert parse("a{3}") == ("repeat", "a", 3, 3)


def test_for_open_count():
    assert parse("a{2,}") == ("repeat", "a", 2, float("inf"))


def test_for_repeat_binds_tightest():
    assert parse("ab*") == ("cat", "a", ("repeat", "b", 0, float("inf")))


def test_for_nothing_to_repeat():
    with pytest.raises(ValueError):
        parse("*a")


def test_for_double_star():
    with pytest.raises(ValueError):
        parse("a**")


def test_for_unclosed_brace():
    with pytest.raises(ValueError):
        parse("a{2")


def test_for_min_bigger_than_max():
    with pytest.raises(ValueError):
        parse("a{3,2}")


def test_for_brace_wo_number():
    with pytest.raises(ValueError):
        parse("a{2{x}")


def test_for_unclosed_brace_after_comma():
    with pytest.raises(ValueError):
        parse("a{2,5")


def test_for_groups_that_repeat():
    assert parse("(ab)*") == ("repeat", ("cat", "a", "b"), 0, float("inf"))


def test_for_question_mark():
    assert parse("a?") == ("repeat", "a", 0, 1)


def test_for_optional_group():
    assert parse("(ab)?") == ("repeat", ("cat", "a", "b"), 0, 1)


def test_for_doubledquestionmarks():
    with pytest.raises(ValueError):
        parse("a??")


def test_for_nothingoptional():
    with pytest.raises(ValueError):
        parse("?a")


def test_after_dot():
    assert parse(r"\.") == "."


def test_after_star():
    assert parse(r"a\*") == ("cat", "a", "*")


def test_after_parenthesis():
    assert parse(r"\(\)") == ("cat", "(", ")")


def test_after_backslash():
    assert parse(r"\\") == "\\"


def test_after_then_repeated():
    assert parse(r"\.*") == ("repeat", ".", 0, float("inf"))


def test_trailing_backslash():
    with pytest.raises(ValueError):
        parse("a\\")


def test_unkown_esc():
    with pytest.raises(ValueError):
        parse(r"\d")


def test_parse_errortip():
    with pytest.raises(ParseError):
        parse("ab)")


def test_leftoverposition():
    with pytest.raises(ParseError) as info:
        parse("ab)")
    assert info.value.position == 2


def test_unclosed_group_position():
    with pytest.raises(ParseError) as info:
        parse("a(bc")
    assert info.value.position == 1


def test_bracepos():
    with pytest.raises(ParseError) as info:
        parse("ab{3,2}")
        assert info.value.position == 2


def testlimitallowed_repeat():  # i need to recheck this because idk if this is right
    assert parse("a{1000}") == ("repeat", "a", 1000, 1000)


def test_repeat_lim_min():
    with pytest.raises(ParseError):
        parse("a{1001}")


def test_repeat_lim_max():
    with pytest.raises(ParseError):
        parse("a{1,1001}")
