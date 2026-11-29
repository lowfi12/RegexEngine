import sys

from regex_engine.chars import at_anchor, char_matches
from regex_engine.errors import CatastrophicBacktracking, MatchError
from regex_engine.parser import parse

MAX_STEPS = 1_000_000
RECURSION_LIMIT = 20_000


class NaiveMatcher:
    def __init__(self, text, max_steps=MAX_STEPS):
        self.text = text
        self.max_steps = max_steps
        self.steps = 0

    def step(self):
        self.steps += 1
        if self.steps > self.max_steps:
            raise CatastrophicBacktracking(f"Gave up after {self.max_steps} steps")

    def match(self, node, indx, k):
        self.step()
        match node:
            case None:
                return k(indx)
            case str() | ("class", _, _):
                if indx < len(self.text) and char_matches(node, self.text[indx]):
                    return k(indx + 1)
                return False
            case ("anchor", kind):
                if at_anchor(kind, self.text, indx):
                    return k(indx)
                return False
            case ("cat", left, right):
                return self.match(left, indx, lambda indx1: self.match(right, indx1, k))
            case ("split", left, right):
                if self.match(left, indx, k):
                    return True
                return self.match(right, indx, k)
            case ("repeat", sub, rmin, rmax):
                return self.match_repeat(sub, rmin, rmax, indx, 0, k)
            case _:
                raise AssertionError(f"unknown node {node!r}")

    def match_repeat(self, sub, rmin, rmax, indx, count, k):
        self.step()
        if count < rmax:

            def afterone(indx1):
                if indx1 == indx and count >= rmin:
                    return False
                return self.match_repeat(sub, rmin, rmax, indx1, count + 1, k)

            if self.match(sub, indx, afterone):
                return True
        if count >= rmin:
            return k(indx)
        return False


def naive_steps(pattern, text, max_steps=MAX_STEPS, search=False):
    node = parse(pattern)
    matcher = NaiveMatcher(text, max_steps)
    if search:
        starts = range(len(text) + 1)
    else:
        starts = [0]
    old_limit = sys.getrecursionlimit()
    sys.setrecursionlimit(max(old_limit, RECURSION_LIMIT))
    try:
        matched = False
        for start in starts:
            if search:
                found = matcher.match(node, start, lambda indx: True)
            else:
                found = matcher.match(node, start, lambda indx: indx == len(text))
            if found:
                matched = True
                break
    except RecursionError:
        raise MatchError("Text or pattern too long for naive eng") from None
    finally:
        sys.setrecursionlimit(old_limit)
    return matched, matcher.steps


def fullmatch_naive(pattern, text, max_steps=MAX_STEPS):
    matched, _ = naive_steps(pattern, text, max_steps)
    return matched


def search_naive(pattern, text, max_steps=MAX_STEPS):
    matched, _ = naive_steps(pattern, text, max_steps, search=True)
    return matched
