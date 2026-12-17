import math
from itertools import islice

from regex_engine.chars import char_matches
from regex_engine.errors import CatastrophicBacktracking, MatchError
from regex_engine.naive import naive_steps
from regex_engine.nfa import fullmatch_nfa, search_nfa
from regex_engine.parser import parse

LAST_CHAR = chr(0x10FFFF)
PREFERRED = ["a", "0", " ", "_", "x"]
MAX_PER_KIND = 5
SUFFIXES = ["!", "a", "0", " ", "_", "=", "@", "\n", "\x00", "/", ";", ")", "}", '"']
ENDINGS = SUFFIXES + [suffix * 2 for suffix in SUFFIXES]


def nullable(node):
    match node:
        case None | ("anchor", _):
            return True
        case ("cat", left, right):
            return nullable(left) and nullable(right)
        case ("split", left, right):
            return nullable(left) or nullable(right)
        case ("repeat", sub, rmin, _):
            return rmin == 0 or nullable(sub)
    return False


def first_atoms(node):
    match node:
        case None | ("anchor", _):
            return []
        case ("cat", left, right):
            if nullable(left):
                return first_atoms(left) + first_atoms(right)
            return first_atoms(left)
        case ("split", left, right):
            return first_atoms(left) + first_atoms(right)
        case ("repeat", sub, _, rmax):
            if rmax == 0:
                return []
            return first_atoms(sub)
    return [node]


def edges(atom):
    match atom:
        case "dot":
            ranges = (("\n", "\n"),)
        case ("class", ranges, _):
            pass
        case _:
            ranges = ((atom, atom),)
    points = ["\x00"]
    for lo, hi in ranges:
        points.append(lo)
        if hi < LAST_CHAR:
            points.append(chr(ord(hi) + 1))
    return points


def common_char(a, b):
    for ch in PREFERRED + edges(a) + edges(b):
        if char_matches(a, ch) and char_matches(b, ch):
            return ch
    return None


def atoms_overlap(a, b):
    return common_char(a, b) is not None


def common_start(left, right):
    for a in first_atoms(left):
        for b in first_atoms(right):
            ch = common_char(a, b)
            if ch is not None:
                return ch
    return None


def shared_start(left, right):
    return common_start(left, right) is not None


def unbounded(node):
    match node:
        case ("repeat", _, _, rmax):
            return rmax == float("inf")
    return False


def subtrees(node):
    yield node
    match node:
        case ("cat", left, right) | ("split", left, right):
            yield from subtrees(left)
            yield from subtrees(right)
        case ("repeat", sub, _, _):
            yield from subtrees(sub)


def loops_at_end(node, tail_ok=True):
    match node:
        case ("cat", left, right):
            yield from loops_at_end(left, tail_ok and nullable(right))
            yield from loops_at_end(right, tail_ok)
        case ("split", left, right):
            yield from loops_at_end(left, tail_ok)
            yield from loops_at_end(right, tail_ok)
        case ("repeat", sub, _, _):
            if tail_ok and unbounded(node):
                yield node
            yield from loops_at_end(sub, tail_ok)


def nested_loops(tree):
    for outer in subtrees(tree):
        if not unbounded(outer):
            continue
        body = outer[1]
        for inner in loops_at_end(body):
            ch = common_start(inner[1], body)
            if ch is not None:
                yield ("nested", outer, inner, ch)


def overlapping_alternation(tree):
    for loop in subtrees(tree):
        if not unbounded(loop):
            continue
        for node in subtrees(loop[1]):
            match node:
                case ("split", left, right):
                    ch = common_start(left, right)
                    if ch is not None:
                        yield ("alternation", loop, node, ch)


def flatten(node):
    match node:
        case ("cat", left, right):
            return flatten(left) + flatten(right)
    return [node]


def sequences(node):
    parts = flatten(node)
    yield parts
    for part in parts:
        match part:
            case ("split", left, right):
                yield from sequences(left)
                yield from sequences(right)
            case ("repeat", sub, _, _):
                yield from sequences(sub)


def made_of(node, ch):
    match node:
        case None:
            return True
        case ("anchor", _):
            return False
        case ("cat", left, right):
            return made_of(left, ch) and made_of(right, ch)
        case ("split", left, right):
            return made_of(left, ch) or made_of(right, ch)
        case ("repeat", sub, rmin, _):
            return rmin == 0 or made_of(sub, ch)
    return char_matches(node, ch)


def loop_takes(loop, ch):
    return any(char_matches(atom, ch) for atom in first_atoms(loop[1]))


def joining_char(first, second, between):
    middle = "".join(shortest(part) for part in between)
    if middle:
        ch = middle[0]
    else:
        ch = common_start(first[1], second[1])
    if ch is None or not loop_takes(first, ch) or not loop_takes(second, ch):
        return None
    if all(made_of(part, ch) for part in between):
        return ch
    return None


def adjacent_loops(tree):
    for parts in sequences(tree):
        for indx, first in enumerate(parts):
            if not unbounded(first):
                continue
            between = []
            for second in parts[indx + 1 :]:
                if unbounded(second):
                    ch = joining_char(first, second, between)
                    if ch is not None:
                        yield ("adjacent", first, second, ch)
                between.append(second)


def static_check(tree):
    found = []
    try:
        for check in (nested_loops, overlapping_alternation, adjacent_loops):
            found.extend(islice(check(tree), MAX_PER_KIND))
    except RecursionError:
        raise MatchError("Pattern too long for the ReDoS checker") from None
    return found


def any_char(atom):
    for ch in PREFERRED + edges(atom):
        if char_matches(atom, ch):
            return ch
    return None


def shortest(node):
    match node:
        case None | ("anchor", _):
            return ""
        case ("cat", left, right):
            return shortest(left) + shortest(right)
        case ("split", left, right):
            return min(shortest(left), shortest(right), key=len)
        case ("repeat", sub, rmin, _):
            return shortest(sub) * rmin
    return any_char(node)


def prefix_to(node, target):
    if node is target:
        return ""
    match node:
        case ("cat", left, right):
            found = prefix_to(left, target)
            if found is not None:
                return found
            found = prefix_to(right, target)
            if found is not None:
                return shortest(left) + found
        case ("split", left, right):
            found = prefix_to(left, target)
            if found is not None:
                return found
            return prefix_to(right, target)
        case ("repeat", sub, _, _):
            return prefix_to(sub, target)
    return None


def attack(pattern, tree, finding):
    _, loop, _, ch = finding
    prefix = prefix_to(tree, loop)
    for suffix in ENDINGS:
        if suffix == ch:
            continue
        texts = [prefix + ch * n + suffix for n in (1, 5, 10)]
        if not any(fullmatch_nfa(pattern, text) for text in texts):
            return prefix, ch, suffix
    return None


def search_attack(pattern, tree, finding):
    _, loop, _, ch = finding
    base = prefix_to(tree, loop)
    prefixes = [base] + [extra + base for extra in SUFFIXES]
    for prefix in prefixes:
        for suffix in ENDINGS:
            if suffix == ch:
                continue
            texts = [prefix + ch * n + suffix for n in (1, 5, 10)]
            if not any(search_nfa(pattern, text) for text in texts):
                return prefix, ch, suffix
    return None


def single_loops(tree):
    for loop in subtrees(tree):
        if not unbounded(loop):
            continue
        atoms = first_atoms(loop[1])
        if not atoms:
            continue
        ch = any_char(atoms[0])
        if ch is not None:
            yield ("single", loop, loop, ch)


def candidates(tree):
    found = static_check(tree)
    try:
        found.extend(islice(single_loops(tree), MAX_PER_KIND))
    except RecursionError:
        raise MatchError("Pattern too long for the ReDoS checker") from None
    return found


SIZES = [4, 8, 16, 32, 64, 128, 256]
CHECK_STEPS = 2_000_000
MAX_DEGREE = 5


def count_steps(pattern, text, search):
    try:
        _, steps = naive_steps(pattern, text, CHECK_STEPS, search=search)
    except CatastrophicBacktracking:
        return None
    return steps


def measure(pattern, prefix, pump, suffix, search):
    table = []
    for n in SIZES:
        steps = count_steps(pattern, prefix + pump * n + suffix, search)
        table.append((n, steps))
        if steps is None:
            break
    return table


def growth(table):
    degrees = []
    for (n1, steps1), (n2, steps2) in zip(table, table[1:]):
        if steps1 is None or steps2 is None:
            break
        degrees.append(math.log(steps2 / steps1) / math.log(n2 / n1))
    return degrees


def classify(table):
    degrees = growth(table)
    if len(degrees) < 2:
        return "exponential", None
    last = degrees[-1]
    speeding_up = degrees[-1] - degrees[-2] > 1
    if speeding_up or last > MAX_DEGREE:
        return "exponential", None
    if round(last) <= 1:
        return "linear", 1
    return "polynomial", round(last)


def dynamic_check(pattern):
    tree = parse(pattern)
    results = []
    tried = set()
    for finding in candidates(tree):
        full_parts = attack(pattern, tree, finding)
        search_parts = search_attack(pattern, tree, finding) or full_parts
        for search, parts in ((False, full_parts), (True, search_parts)):
            if parts is None or (parts, search) in tried:
                continue
            tried.add((parts, search))
            table = measure(pattern, *parts, search)
            results.append(
                {
                    "kind": finding[0],
                    "attack": parts,
                    "search": search,
                    "table": table,
                    "verdict": classify(table),
                }
            )
    return results
