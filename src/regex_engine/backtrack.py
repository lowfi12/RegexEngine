from regex_engine.parser import RE_REPEAT_LIMIT, parse


def backtrackmatch(node, text, indx):
    match node:
        case None:
            yield indx
        case "dot":
            if indx < len(text):
                yield indx + 1
        case str():
            if indx < len(text) and text[indx] == node:
                yield indx + 1
        case ("cat", left, right):
            yield from backtrackmatch_cat(left, right, text, indx)
        case ("split", left, right):
            yield from backtrackmatch(left, text, indx)
            yield from backtrackmatch(right, text, indx)
        case ("repeat", sub, rmin, rmax):
            yield from backtrackmatch_repeat(sub, rmin, rmax, text, indx)
        case _:
            raise AssertionError(f"unkown node {node!r}")


def backtrackmatch_cat(left, right, text, indx):
    met = set()
    for indx1 in backtrackmatch(left, text, indx):
        if indx1 in met:
            continue
        met.add(indx1)
        yield from backtrackmatch(right, text, indx1)


def backtrackmatch_repeat(sub, rmin, rmax, text, indx):
    rmax = min(rmax, RE_REPEAT_LIMIT)
    output = []
    if rmin == 0:
        output.append(indx)
    start = {indx}
    for i in range(1, rmax + 1):
        found = set()
        for indx1 in start:
            for indx2 in backtrackmatch(sub, text, indx1):
                found.add(indx2)
                if i >= rmin:
                    output.append(indx2)
        if not found:
            break
        start = found
    yield from reversed(output)


def fullmatch_backtrack(pattern, text):
    node = parse(pattern)
    for indx in backtrackmatch(node, text, 0):
        if indx == len(text):
            return True
    return False
