RE_REPEAT_LIMIT = 1000
VALIDAFTERS = "\\.*+?{}()|[]^$"


class ParseError(ValueError):
    def __init__(self, message, position):
        super().__init__(f"{message} at position {position}")
        self.message = message
        self.position = position


def parse(r):
    try:
        indx, node = parse_split(r, 0)
    except RecursionError:
        raise ParseError("Recursion limit reached", 0) from None
    if indx != len(r):
        raise ParseError(f"Parsing error {r[indx]!r}", indx)
    return node


def parse_split(r, indx):
    indx, prev = parse_concat(r, indx)
    while indx < len(r) and r[indx] == "|":
        indx, node = parse_concat(r, indx + 1)
        prev = ("split", prev, node)
    return indx, prev


def parse_concat(r, indx):
    prev = None
    while indx < len(r):
        if r[indx] in "|)":
            break
        indx, node = parse_node(r, indx)
        if prev is None:
            prev = node
        else:
            prev = ("cat", prev, node)
    return indx, prev


def parse_node(r, indx):
    start = indx
    ch = r[indx]
    indx += 1
    if ch == "\\":
        if indx >= len(r):
            raise ParseError("Nothing to escape", start)
        esc = r[indx]
        if esc not in VALIDAFTERS:
            raise ParseError(f"Invalid escape\\{esc} ", start)
        return parse_postfix(r, indx + 1, esc)
    if ch == ".":
        return parse_postfix(r, indx, "dot")
    elif ch == "(":
        indx, node = parse_split(r, indx)
        if indx >= len(r) or r[indx] != ")":
            raise ParseError("Missing ')' for '('  ", start)
        return parse_postfix(r, indx + 1, node)
    elif ch in "*+?{":
        raise ParseError(f"NOthing to  repeat: {ch!r}", start)
    elif ch in "}[]^$":
        raise ParseError(f"Unexpected {ch!r}", start)
    return parse_postfix(r, indx, ch)


def parse_postfix(r, indx, node):
    if indx >= len(r) or r[indx] not in "*+?{":
        return indx, node
    start = indx
    ch = r[indx]
    indx += 1
    if ch == "*":
        return indx, ("repeat", node, 0, float("inf"))
    if ch == "+":
        return indx, ("repeat", node, 1, float("inf"))
    if ch == "?":
        return indx, ("repeat", node, 0, 1)
    indx, rmin = parse_int(r, indx)
    if rmin is None:
        raise ParseError("Expected a number after '{' ", start)
    rmax = rmin
    if indx < len(r) and r[indx] == ",":
        indx, rmax = parse_int(r, indx + 1)
        if rmax is None:
            rmax = float("inf")
    if indx >= len(r) or r[indx] != "}":
        raise ParseError("Missing '}' for '{' ", start)
    if rmax < rmin:
        raise ParseError("Min bigger than max", start)
    if rmin > RE_REPEAT_LIMIT or (rmax > RE_REPEAT_LIMIT and rmax != float("inf")):
        raise ParseError(f"Repeat count higher {RE_REPEAT_LIMIT} ", start)
    return indx + 1, ("repeat", node, rmin, rmax)


def parse_int(r, indx):
    start = indx
    while len(r) > indx and r[indx] in "1234567890":
        indx += 1
    if indx - start > 4:
        raise ParseError("Int too long", start)
    if start == indx:
        return indx, None
    return indx, int(r[start:indx])
