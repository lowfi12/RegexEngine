from regex_engine.chars import char_matches

LAST_CHAR = chr(0x10FFFF)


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
    for ch in edges(a) + edges(b):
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
    found = []
    for outer in subtrees(tree):
        if not unbounded(outer):
            continue
        body = outer[1]
        for inner in loops_at_end(body):
            ch = common_start(inner[1], body)
            if ch is not None:
                found.append(("nested", outer, inner, ch))
    return found


def overlapping_alternation(tree):
    found = []
    for loop in subtrees(tree):
        if not unbounded(loop):
            continue
        for node in subtrees(loop[1]):
            match node:
                case ("split", left, right):
                    ch = common_start(left, right)
                    if ch is not None:
                        found.append(("alternation", loop, node, ch))
    return found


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


def adjacent_loops(tree):
    found = []
    for parts in sequences(tree):
        for indx, first in enumerate(parts):
            if not unbounded(first):
                continue
            for second in parts[indx + 1 :]:
                if unbounded(second):
                    ch = common_start(first[1], second[1])
                    if ch is not None:
                        found.append(("adjacent", first, second, ch))
                if not nullable(second):
                    break
    return found


def static_check(tree):
    return nested_loops(tree) + overlapping_alternation(tree) + adjacent_loops(tree)
