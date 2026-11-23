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
