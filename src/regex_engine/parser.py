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
    if ch == ".":
        return indx, "dot"
    if ch == "(":
        indx, node = parse_split(r, indx)
        if indx >= len(r) or r[indx] != ")":
            raise ValueError(f"Missing ')' for '(' at index position {start}")
        return indx + 1, node
    if ch in "*+?{}":
        raise ValueError(f"{ch!r} not yet supported at {start}")
    return indx, ch
