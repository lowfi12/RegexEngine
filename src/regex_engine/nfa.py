from regex_engine.chars import char_matches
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
            case str() | ("class", _, _):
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


def nfa_expand(edges, states):
    seen = set(states)
    stack = list(states)
    steps = 0
    while stack:
        state = stack.pop()
        steps += 1
        for cond, dst in edges[state]:
            if cond is None and dst not in seen:
                seen.add(dst)
                stack.append(dst)
    return seen, steps


def nfa_step(edges, states, ch):
    found = set()
    for state in states:
        for cond, dst in edges[state]:
            if cond is not None and char_matches(cond, ch):
                found.add(dst)
    return found


def nfa_steps(pattern, text, max_states=MAX_STATES):
    edges, start, end = compile_nfa(pattern, max_states)
    current, steps = nfa_expand(edges, {start})
    for ch in text:
        current, count = nfa_expand(edges, nfa_step(edges, current, ch))
        steps += count
        if not current:
            break
    return end in current, steps


def fullmatch_nfa(pattern, text):
    matched, _ = nfa_steps(pattern, text)
    return matched
