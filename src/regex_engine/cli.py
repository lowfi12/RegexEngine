import argparse

from regex_engine.errors import MatchError
from regex_engine.parser import ParseError
from regex_engine.redos import CHECK_STEPS, dynamic_check

KIND_NAMES = {
    "nested": "nested loops",
    "alternation": "overlapping alternation",
    "adjacent": "adjacent loops",
    "single": "single loop",
}
SAFE = 0
VULNERABLE = 1
BAD_PATTERN = 2


def is_vulnerable(verdict):
    kind, degree = verdict
    return kind == "exponential" or degree >= 2


def describe_verdict(verdict):
    kind, degree = verdict
    if kind == "polynomial":
        return f"polynomial, degree {degree}"
    return kind


def describe_attack(parts):
    prefix, pump, suffix = parts
    return f"{prefix!r} + {pump!r} * n + {suffix!r}"


def describe_steps(steps):
    if steps is None:
        return f"gave up (over {CHECK_STEPS:,})"
    return f"{steps:,}"


def report(result):
    mode = "search" if result["search"] else "full match"
    verdict = describe_verdict(result["verdict"])
    lines = [f"{KIND_NAMES[result['kind']]}, {mode}: {verdict}"]
    if is_vulnerable(result["verdict"]):
        lines[0] += "  <- vulnerable"
    lines.append(f"  attack: {describe_attack(result['attack'])}")
    lines.append(f"  {'n':>5}  steps")
    for n, steps in result["table"]:
        lines.append(f"  {n:>5}  {describe_steps(steps)}")
    return "\n".join(lines)


def check(pattern, fullmatch=False):
    try:
        results = dynamic_check(pattern)
    except (ParseError, MatchError) as error:
        print(f"error: {error}")
        return BAD_PATTERN
    if fullmatch:
        results = [r for r in results if not r["search"]]
    print(f"pattern: {pattern}")
    if not results:
        print("no loops to attack: safe")
        return SAFE
    for result in results:
        print()
        print(report(result))
    print()
    if any(is_vulnerable(r["verdict"]) for r in results):
        print("verdict: VULNERABLE")
        return VULNERABLE
    print("verdict: safe (steps grow linearly in every attack)")
    return SAFE


def main(argv=None):
    parser = argparse.ArgumentParser(prog="regex-engine")
    commands = parser.add_subparsers(dest="command", required=True)
    check_command = commands.add_parser("check", help="check a pattern for ReDoS")
    check_command.add_argument("pattern")
    check_command.add_argument(
        "--fullmatch", action="store_true", help="only check full matching"
    )
    args = parser.parse_args(argv)
    if args.command == "check":
        return check(args.pattern, args.fullmatch)
    return SAFE
