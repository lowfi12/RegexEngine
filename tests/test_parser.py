import pytest

from regex_engine.parser import ParseError, parse

INF = float("inf")

VALID = [
    # basics
    ("a", "a"),
    (".", "dot"),
    ("ab", ("cat", "a", "b")),
    ("", None),
    # alternation and groups
    ("a|b", ("split", "a", "b")),
    ("a|b|c", ("split", ("split", "a", "b"), "c")),
    ("ab|c", ("split", ("cat", "a", "b"), "c")),
    ("a(b|c)", ("cat", "a", ("split", "b", "c"))),
    ("((a))", "a"),
    ("a|", ("split", "a", None)),
    # repetition
    ("a*", ("repeat", "a", 0, INF)),
    ("a+", ("repeat", "a", 1, INF)),
    ("a?", ("repeat", "a", 0, 1)),
    ("a{3}", ("repeat", "a", 3, 3)),
    ("a{2,5}", ("repeat", "a", 2, 5)),
    ("a{2,}", ("repeat", "a", 2, INF)),
    ("a{1000}", ("repeat", "a", 1000, 1000)),
    ("ab*", ("cat", "a", ("repeat", "b", 0, INF))),
    ("(ab)*", ("repeat", ("cat", "a", "b"), 0, INF)),
    ("(ab)?", ("repeat", ("cat", "a", "b"), 0, 1)),
    # escapes
    (r"\.", "."),
    (r"a\*", ("cat", "a", "*")),
    (r"\(\)", ("cat", "(", ")")),
    (r"\\", "\\"),
    (r"\.*", ("repeat", ".", 0, INF)),
    (r"\[", "["),
    (r"\$", "$"),
    # classes
    ("[abc]", ("class", (("a", "a"), ("b", "b"), ("c", "c")), False)),
    ("[a-z]", ("class", (("a", "z"),), False)),
    ("[^ab]", ("class", (("a", "a"), ("b", "b")), True)),
    ("[-a]", ("class", (("-", "-"), ("a", "a")), False)),
    (r"[\]]", ("class", (("]", "]"),), False)),
    ("[.]", ("class", ((".", "."),), False)),
    (r"\d", ("class", (("0", "9"),), False)),
    (r"\D", ("class", (("0", "9"),), True)),
    (r"[\d_]", ("class", (("0", "9"), ("_", "_")), False)),
    ("^a$", ("cat", ("cat", ("anchor", "^"), "a"), ("anchor", "$"))),
    ("(^)*", ("repeat", ("anchor", "^"), 0, INF)),
]

INVALID = [
    "a]",
    "(" * 1000 + "a" + ")" * 1000,
    "a{" + "9" * 5000 + "}",
    "ab)",
    "(ab",
    "*a",
    "?a",
    "a**",
    "a??",
    "a{",
    "a{2",
    "a{x}",
    "a{2,5",
    "a{3,2}",
    "a{1001}",
    "a{1,1001}",
    "a\\",
    "[ab",
    "[]",
    "[^]",
    "[z-a]",
    r"[\D]",
    r"\q",
    "^*",
    "$+",
    "a$?",
]


@pytest.mark.parametrize("pattern, expected", VALID)
def test_valid_patterns(pattern, expected):
    assert parse(pattern) == expected


@pytest.mark.parametrize("pattern", INVALID)
def test_invalid_patterns(pattern):
    with pytest.raises(ParseError):
        parse(pattern)


def test_for_leftover_position():
    with pytest.raises(ParseError) as info:
        parse("ab)")
    assert info.value.position == 2


def test_for_unclosed_group_position():
    with pytest.raises(ParseError) as info:
        parse("a(bc")
    assert info.value.position == 1


def test_for_brace_position():
    with pytest.raises(ParseError) as info:
        parse("ab{3,2}")
    assert info.value.position == 2
