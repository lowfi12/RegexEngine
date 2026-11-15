def char_matches(node, ch):
    if node == "dot":
        return ch != "\n"
    return node == ch
