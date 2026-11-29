INF = float("inf")


def desugar(node):
    match node:
        case None:
            return None
        case str() | ("class", _, _) | ("anchor", _):
            return node
        case ("cat", left, right):
            return ("cat", desugar(left), desugar(right))
        case ("split", left, right):
            return ("split", desugar(left), desugar(right))
        case ("repeat", sub, rmin, rmax):
            return desugar_repeat(desugar(sub), rmin, rmax)
        case _:
            raise AssertionError(f"unknown node {node!r}")


def desugar_repeat(sub, rmin, rmax):
    pieces = [sub] * rmin
    if rmax == INF:
        pieces.append(("repeat", sub, 0, INF))
    else:
        pieces.extend([("split", sub, None)] * (rmax - rmin))
    return concat(pieces)


def concat(pieces):
    if not pieces:
        return None
    if len(pieces) == 1:
        return pieces[0]
    mid = len(pieces) // 2
    return ("cat", concat(pieces[:mid]), concat(pieces[mid:]))
