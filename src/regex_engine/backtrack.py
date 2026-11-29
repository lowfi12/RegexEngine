from regex_engine.chars import at_anchor, char_matches
from regex_engine.errors import MatchError
from regex_engine.parser import parse


def backtrackmatch(node, text, indx):
    match node:
        case None:
            yield indx
        case str() | ("class", _, _):
            if indx < len(text) and char_matches(node, text[indx]):
                yield indx + 1
        case ("anchor", kind):
            if at_anchor(kind, text, indx):
                yield indx
        case ("cat", left, right):
            yield from backtrackmatch_cat(left, right, text, indx)
        case ("split", left, right):
            yield from backtrackmatch(left, text, indx)
            yield from backtrackmatch(right, text, indx)
        case ("repeat", sub, rmin, rmax):
            yield from backtrackmatch_repeat(sub, rmin, rmax, text, indx)
        case _:
            raise AssertionError(f"unknown node {node!r}")


def backtrackmatch_cat(left, right, text, indx):
    met = set()
    for indx1 in backtrackmatch(left, text, indx):
        if indx1 in met:
            continue
        met.add(indx1)
        yield from backtrackmatch(right, text, indx1)


def backtrackmatch_repeat(sub, rmin, rmax, text, indx):
    output = []
    seen = set()
    if rmin == 0:
        output.append(indx)
        seen.add(indx)
    current = {indx}
    i = 0
    while i < rmax and current:
        i += 1
        found = set()
        for indx1 in current:
            for indx2 in backtrackmatch(sub, text, indx1):
                found.add(indx2)
        if i >= rmin:
            if found <= seen:
                break
            output.extend(found - seen)
            seen |= found
        current = found
    yield from reversed(output)


def fullmatch_backtrack(pattern, text):
    node = parse(pattern)
    try:
        for indx in backtrackmatch(node, text, 0):
            if indx == len(text):
                return True
    except RecursionError:
        raise MatchError("Pattern too long for the backtracker") from None
    return False


def search_backtrack(pattern, text):
    node = parse(pattern)
    try:
        for start in range(len(text) + 1):
            for _ in backtrackmatch(node, text, start):
                return True
    except RecursionError:
        raise MatchError("Pattern too long for the backtracker") from None
    return False
