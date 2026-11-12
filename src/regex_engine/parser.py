VALIDAFTERS = "\\.*+?{}()|[]^$"


def parse(r):
    indx, node = parse_split(r, 0)
    if indx != len(r):
        raise ValueError(f"Parsing failed{r[indx]!r} at index position {indx}")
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
            raise ValueError(f"NOthing to escape at index position{start}")
        esc = r[indx]
        if esc not in VALIDAFTERS:
            raise ValueError(f"Invalid escape\\{esc} at index position {start}")
        return parse_postfix(r, indx + 1, esc)
    if ch == ".":
        return parse_postfix(r, indx, "dot")
    elif ch == "(":
        indx, node = parse_split(r, indx)
        if indx >= len(r) or r[indx] != ")":
            raise ValueError(f"Missing ')' for '(' at index position {start}")
        return parse_postfix(r, indx + 1, node)
    elif ch in "*+?{":
        raise ValueError(f"Nothing to repeat: {ch!r} at index {start} ")
    elif (
        ch in "*+?{}"
    ):  # this is becoming reduntant but I cant be bothered to fix it rn
        raise ValueError(f"{ch!r} not yet supported at {start}")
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
        raise ValueError(f"Expected a number after '{{' at posotion {start}")
    rmax = rmin
    if indx < len(r) and r[indx] == ",":
        indx, rmax = parse_int(r, indx + 1)
        if rmax is None:
            rmax = float("inf")
    if indx >= len(r) or r[indx] != "}":
        raise ValueError(f"Missing '}}' for '{{' at index position {start}")
    if rmax < rmin:
        raise ValueError(f"Min bigger than max in {start}")
    return indx + 1, ("repeat", node, rmin, rmax)


def parse_int(r, indx):
    start = indx
    while len(r) > indx and r[indx] in "1234567890":
        indx += 1
    if start == indx:
        return indx, None
    return indx, int(r[start:indx])
