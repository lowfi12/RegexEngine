def char_matches(node, ch):
    if node == "dot":
        return ch != "\n"
    match node:
        case ("class", ranges, negated):
            inside = False
            for lo, hi in ranges:
                if lo <= ch <= hi:
                    inside = True
                    break
            return inside != negated
    return node == ch


def at_anchor(kind, text, indx):
    if kind == "^":
        return indx == 0
    return indx == len(text) or (indx == len(text) - 1 and text[-1] == "\n")
