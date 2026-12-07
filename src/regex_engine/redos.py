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


def atoms_overlap(a, b):
    for ch in edges(a) + edges(b):
        if char_matches(a, ch) and char_matches(b, ch):
            return True
    return False


def shared_start(left, right):
    for a in first_atoms(left):
        for b in first_atoms(right):
            if atoms_overlap(a, b):
                return True
    return False
