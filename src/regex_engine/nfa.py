from regex_engine.chars import at_anchor, char_matches
from regex_engine.desugar import INF, desugar
from regex_engine.errors import MatchError
from regex_engine.parser import parse

MAX_STATES = 100_000


class NFABuilder:
    def __init__(self, max_states=MAX_STATES):
        self.edges = []
        self.max_states = max_states

    def new_state(self):
        if len(self.edges) >= self.max_states:
            raise MatchError(f"NFA needs more than {self.max_states} states")
        self.edges.append([])
        return len(self.edges) - 1

    def link(self, src, cond, dst):
        self.edges[src].append((cond, dst))

    def build(self, node, start, end):
        match node:
            case None:
                self.link(start, None, end)
            case str() | ("class", _, _) | ("anchor", _):
                self.link(start, node, end)
            case ("cat", left, right):
                mid = self.new_state()
                self.build(left, start, mid)
                self.build(right, mid, end)
            case ("split", left, right):
                self.build(left, start, end)
                self.build(right, start, end)
            case ("repeat", sub, 0, rmax) if rmax == INF:
                loop = self.new_state()
                self.link(start, None, loop)
                self.build(sub, loop, loop)
                self.link(loop, None, end)
            case _:
                raise AssertionError(f"Unknown node {node!r}")


def compile_nfa(pattern, max_states=MAX_STATES):
    node = parse(pattern)
    builder = NFABuilder(max_states)
    start = builder.new_state()
    end = builder.new_state()
    try:
        builder.build(desugar(node), start, end)
    except RecursionError:
        raise MatchError("Pattern too long for NFA") from None
    return builder.edges, start, end


def is_anchor(cond):
    return isinstance(cond, tuple) and cond[0] == "anchor"


def nfa_expand(edges, states, text, indx):
    seen = set(states)
    stack = list(states)
    steps = 0
    while stack:
        state = stack.pop()
        steps += 1
        for cond, dst in edges[state]:
            if dst in seen:
                continue
            if cond is None or (is_anchor(cond) and at_anchor(cond[1], text, indx)):
                seen.add(dst)
                stack.append(dst)
    return seen, steps


def nfa_step(edges, states, ch):
    found = set()
    for state in states:
        for cond, dst in edges[state]:
            if cond is None or is_anchor(cond):
                continue
            if char_matches(cond, ch):
                found.add(dst)
    return found


def nfa_steps(pattern, text, max_states=MAX_STATES, search=False):
    edges, start, end = compile_nfa(pattern, max_states)
    current, steps = nfa_expand(edges, {start}, text, 0)
    for indx, ch in enumerate(text):
        if search and end in current:
            return True, steps
        moved = nfa_step(edges, current, ch)
        if search:
            moved.add(start)
        current, count = nfa_expand(edges, moved, text, indx + 1)
        steps += count
        if not current:
            break
    return end in current, steps


def fullmatch_nfa(pattern, text):
    matched, _ = nfa_steps(pattern, text)
    return matched


def search_nfa(pattern, text):
    matched, _ = nfa_steps(pattern, text, search=True)
    return matched
