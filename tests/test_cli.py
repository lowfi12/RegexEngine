import pytest

from regex_engine.cli import BAD_PATTERN, SAFE, VULNERABLE, is_vulnerable, main


@pytest.mark.parametrize(
    "verdict, expected",
    [
        (("exponential", None), True),
        (("polynomial", 3), True),
        (("polynomial", 2), True),
        (("linear", 1), False),
    ],
)
def test_is_vulnerable(verdict, expected):
    assert is_vulnerable(verdict) == expected


@pytest.mark.parametrize(
    "pattern, code",
    [
        ("(a+)+b", VULNERABLE),
        (".*(.*=.*)", VULNERABLE),
        (r"\d+\s*\d+$", VULNERABLE),
        ("(a|ab)*c", VULNERABLE),
        (r"^\s+|\s+$", VULNERABLE),
        ("^[a-z]+$", SAFE),
        ("abc", SAFE),
        ("(ab", BAD_PATTERN),
    ],
)
def test_check_exit_code(pattern, code):
    assert main(["check", pattern]) == code


@pytest.mark.parametrize(
    "pattern, code",
    [
        ("(a+)+b", VULNERABLE),
        ("(a|ab)*c", SAFE),
        ("[a-z]+@[a-z]+", SAFE),
    ],
)
def test_check_fullmatch_only(pattern, code):
    assert main(["check", "--fullmatch", pattern]) == code


def test_fullmatch_hides_search_results(capsys):
    main(["check", "--fullmatch", "(a|ab)*c"])
    assert "search" not in capsys.readouterr().out


def test_check_prints_attack_and_table(capsys):
    main(["check", "(a+)+b"])
    out = capsys.readouterr().out
    assert "nested loops, full match: exponential" in out
    assert "attack: '' + 'a' * n + '!'" in out
    assert "gave up (over 2,000,000)" in out
    assert "verdict: VULNERABLE" in out


def test_check_reports_parse_error(capsys):
    main(["check", "(ab"])
    assert "error: Missing ')'" in capsys.readouterr().out


def test_no_command_is_a_usage_error():
    with pytest.raises(SystemExit):
        main([])
