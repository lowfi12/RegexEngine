from regex_engine.chars import char_matches
from regex_engine.parser import parse


def naivematching(node, text, indx, cont):
    match node:
        case None:
            return cont(indx)
        case str():
            if indx < len(text) and char_matches(node, text[indx]):
                return cont(indx + 1)
            return False
        case ("cat", left, right):
            return naivematching(
                left, text, indx, lambda j: naivematching(right, text, j, cont)
            )
        case ("split", left, right):
            return naivematching(left, text, indx, cont) or naivematching(
                right, text, indx, cont
            )
        case ("repeat", sub, rmin, rmax):
            return naivematch_repeat(sub, rmin, rmax, text, indx, cont, 0)
        case _:
            raise AssertionError(f"unkown node {node!r}")


def naivematch_repeat(sub, rmin, rmax, text, indx, cont, count):
    if count < rmax:

        def after_one(j):
            if j == indx and count >= rmin:
                return False
            return naivematch_repeat(sub, rmin, rmax, text, j, cont, count + 1)

        if naivematching(sub, text, indx, after_one):
            return True
    return count >= rmin and cont(indx)


def fullmatch_naive(pattern, text):
    node = parse(pattern)
    return naivematching(node, text, 0, lambda j: j == len(text))
