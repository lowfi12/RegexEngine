import pytest

from regex_engine.chars import char_matches
from regex_engine.errors import MatchError
from regex_engine.naive import naive_steps
from regex_engine.parser import parse
from regex_engine.redos import (
    atoms_overlap,
    attack,
    classify,
    dynamic_check,
    made_of,
    nullable,
    search_attack,
    shared_start,
    single_loops,
    static_check,
)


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


@pytest.mark.parametrize(
    "pattern, kinds",
    [
        ("(a+)+", {"nested"}),
        ("(a*)*", {"nested"}),
        (r"(\w+\s?)*", {"nested"}),
        ("(a+)+b", {"nested"}),
        ("(x+x+)+y", {"nested", "adjacent"}),
        ("(a|a)*", {"alternation"}),
        ("(a|aa)*b", {"alternation"}),
        (r"(\d|\w)+", {"alternation"}),
        ("(a|b|a)*", {"alternation"}),
        (".*(.*=.*)", {"adjacent"}),
        ("a*a*", {"adjacent"}),
        (r"\d+\s*\d+", {"adjacent"}),
        ('".*``.*``.*"', {"adjacent"}),
        ("^/([^/]+)-([^/]+)/?$", {"adjacent"}),
        ("[a-z]+-[0-9]+", set()),
        ("(a+b)*", set()),
        ("(xa+)+", set()),
        ("((a|b)c)*", set()),
        ("a+b+", set()),
        (r"\d+\.\d+", set()),
        ("[a-z]+@[a-z]+", set()),
        ("(a|b)*", set()),
        ("abc", set()),
        ("^a{2,5}$", set()),
    ],
)
def test_static_check(pattern, kinds):
    found = static_check(parse(pattern))
    assert {finding[0] for finding in found} == kinds


@pytest.mark.parametrize(
    "pattern, ch, expected",
    [
        ("``", "`", True),
        ("-", "-", True),
        ("-", "a", False),
        (r"\s*", "a", True),
        ("(a|b)c", "a", False),
        ("^", "a", False),
    ],
)
def test_made_of(pattern, ch, expected):
    assert made_of(parse(pattern), ch) == expected


def test_static_check_reports_the_shared_character():
    (finding,) = static_check(parse("(a+)+b"))
    kind, outer, inner, ch = finding
    assert kind == "nested"
    assert outer == ("repeat", ("repeat", "a", 1, float("inf")), 1, float("inf"))
    assert inner == ("repeat", "a", 1, float("inf"))
    assert ch == "a"


def test_static_check_caps_findings():
    assert len(static_check(parse("a*" * 300))) == 5


ATTACKS = [
    ("(a+)+b", ("", "a", "!")),
    ("^x(a+)+$", ("x", "a", "!")),
    ("(a|aa)*b", ("", "a", "!")),
    (r"(\w+\s?)*$", ("", "a", "!")),
    (".*(.*=.*)", ("", "a", "!")),
    (r"\d+\s*\d+$", ("", "0", "!")),
    ("^/([^/]+)-([^/]+)/?$", ("/", "-", "//")),
]


@pytest.mark.parametrize("pattern, expected", ATTACKS)
def test_attack_parts(pattern, expected):
    tree = parse(pattern)
    finding = static_check(tree)[0]
    assert attack(pattern, tree, finding) == expected


@pytest.mark.parametrize("pattern", ["(a+)+b", "^x(a+)+$", r"(\w+\s?)*$"])
def test_attack_makes_naive_engine_explode(pattern):
    tree = parse(pattern)
    prefix, pump, suffix = attack(pattern, tree, static_check(tree)[0])
    _, small = naive_steps(pattern, prefix + pump * 10 + suffix)
    _, big = naive_steps(pattern, prefix + pump * 14 + suffix)
    assert big > 10 * small


def test_static_check_long_pattern_raises_match_error():
    with pytest.raises(MatchError):
        static_check(parse("a" * 1500))


def test_attack_gives_up_when_nothing_breaks_the_match():
    pattern = "(.|\n)*"
    tree = parse(pattern)
    finding = ("adjacent", tree, tree, "a")
    assert attack(pattern, tree, finding) is None


EXPONENTIAL = [(4, 100), (8, 1_600), (16, 400_000), (32, None)]
CUBIC = [(16, 1_000), (32, 8_000), (64, 64_000), (128, 512_000), (256, None)]
QUADRATIC = [(16, 1_000), (32, 4_000), (64, 16_000), (128, 64_000)]
LINEAR = [(16, 100), (32, 200), (64, 400), (128, 800)]


@pytest.mark.parametrize(
    "table, expected",
    [
        (EXPONENTIAL, ("exponential", None)),
        (CUBIC, ("polynomial", 3)),
        (QUADRATIC, ("polynomial", 2)),
        (LINEAR, ("linear", 1)),
        ([(4, None)], ("exponential", None)),
    ],
)
def test_classify(table, expected):
    assert classify(table) == expected


def verdicts(pattern, search):
    results = dynamic_check(pattern)
    return {r["verdict"] for r in results if r["search"] == search}


def test_dynamic_check_finds_exponential():
    assert ("exponential", None) in verdicts("(a+)+b", search=False)


def test_dynamic_check_finds_polynomial():
    assert ("polynomial", 2) in verdicts(r"\d+\s*\d+$", search=False)
    assert ("polynomial", 3) in verdicts(".*(.*=.*)", search=True)


def test_dynamic_check_clears_false_alarm():
    assert verdicts("(a|ab)*c", search=False) == {("linear", 1)}


def test_dynamic_check_pattern_without_loops_has_nothing_to_run():
    assert dynamic_check("abc") == []


def test_single_loops_finds_every_unbounded_loop():
    found = list(single_loops(parse("a*b+c?")))
    assert [(kind, ch) for kind, _, _, ch in found] == [
        ("single", "a"),
        ("single", "b"),
    ]


def test_search_attack_makes_search_fail_everywhere():
    pattern = r"^\s+|\s+$"
    tree = parse(pattern)
    finding = list(single_loops(tree))[1]
    assert search_attack(pattern, tree, finding) == ("!", " ", "!")


@pytest.mark.parametrize(
    "pattern",
    [r"\s+$", r"^\s+|\s+$", "[a-z]+@[a-z]+", r"\d+\.\d+", "(a|ab)*c"],
)
def test_dynamic_check_finds_quadratic_search(pattern):
    assert verdicts(pattern, search=False) == {("linear", 1)}
    assert ("polynomial", 2) in verdicts(pattern, search=True)


@pytest.mark.parametrize("pattern", ["ab*c", "^a*c", "^[a-z]+$", "(a|b)*"])
def test_dynamic_check_linear_in_both_modes(pattern):
    assert verdicts(pattern, search=False) == {("linear", 1)}
    assert verdicts(pattern, search=True) == {("linear", 1)}
