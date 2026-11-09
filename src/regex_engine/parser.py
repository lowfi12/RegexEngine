def parse(r):
    indx, node = parse_concat(r, 0)
    if indx != len(r):
        raise ValueError(f"Parsing failed{r[indx]!r} at index position {indx}")
    return node


def parse_concat(r, indx):
    prev = None
    while indx < len(r):
        if r[indx] in '|)':
            break
        indx, node = parse_node(r, indx)
        if prev is None:
            prev = node
        else:
            prev = ("cat", prev, node)
    return indx, prev


def parse_node(r, indx):
    ch = r[indx]
    indx += 1
    if ch == ".":
        return indx, "dot"
    if ch in "()*+?{}":
        raise ValueError(f"{ch!r} at position {indx-1} is not valid in this version")
    return indx, ch
