RE_REPEAT_LIMIT = 1000
VALIDAFTERS = "\\.*+?{}()|[]^$-"
DIGIT = (("0", "9"),)
WORD = (("0", "9"), ("A", "Z"), ("_", "_"), ("a", "z"))
SPACE = (("\t", "\r"), (" ", " "))
SHORTHANDS = {"d": DIGIT, "w": WORD, "s": SPACE}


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
        raise ParseError(f"Unmatched Error {r[indx]!r}", indx)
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
        if esc.lower() in SHORTHANDS:
            node = ("class", SHORTHANDS[esc.lower()], esc.isupper())
            return parse_postfix(r, indx + 1, node)
        if esc not in VALIDAFTERS:
            raise ParseError(f"Invalid escape \\{esc}", start)
        return parse_postfix(r, indx + 1, esc)
    if ch == ".":
        return parse_postfix(r, indx, "dot")
    elif ch == "(":
        indx, node = parse_split(r, indx)
        if indx >= len(r) or r[indx] != ")":
            raise ParseError("Missing ')' for '('", start)
        return parse_postfix(r, indx + 1, node)
    elif ch == "[":
        return parse_class(r, indx, start)
    elif ch in "*+?{":
        raise ParseError(f"Nothing to repeat: {ch!r}", start)
    elif ch in "^$":
        return indx, ("anchor", ch)
    elif ch in "}]":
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
        raise ParseError(f"Repeat count higher than {RE_REPEAT_LIMIT} ", start)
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


def parse_class(r, indx, start):
    negated = False
    if indx < len(r) and r[indx] == "^":
        negated = True
        indx += 1
    ranges = []
    while True:
        if indx >= len(r):
            raise ParseError("Missing ']' for '['", start)
        if r[indx] == "]":
            break
        if r[indx] == "\\" and indx + 1 < len(r) and r[indx + 1] in SHORTHANDS:
            ranges.extend(SHORTHANDS[r[indx + 1]])
            indx += 2
            continue
        item = indx
        indx, lo = parse_class_char(r, indx)
        if indx + 1 < len(r) and r[indx] == "-" and r[indx + 1] != "]":
            indx, hi = parse_class_char(r, indx + 1)
            if hi < lo:
                raise ParseError(f"Bad range {lo}-{hi}", item)
            ranges.append((lo, hi))
        else:
            ranges.append((lo, lo))
    if not ranges:
        raise ParseError("Empty class", start)
    return parse_postfix(r, indx + 1, ("class", tuple(ranges), negated))


def parse_class_char(r, indx):
    ch = r[indx]
    if ch != "\\":
        return indx + 1, ch
    if indx + 1 >= len(r):
        raise ParseError("Nothing to escape", indx)
    esc = r[indx + 1]
    if esc not in VALIDAFTERS:
        raise ParseError(f"Invalid escape \\{esc} in class", indx)
    return indx + 2, esc
