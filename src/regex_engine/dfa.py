from regex_engine.chars import at_anchor
from regex_engine.nfa import MAX_STATES, compile_nfa, nfa_expand, nfa_step

MAX_DFA_STATES = 10_000


class LazyDFA:
    def __init__(self, edges, start, end, max_dfa_states=MAX_DFA_STATES, search=False):
        self.edges = edges
        self.search = search
        self.nfa_start = start
        self.end = end
        self.max_dfa_states = max_dfa_states
        self.sets = []
        self.ids = {}
        self.cache = {}
        self.hits = 0
        self.misses = 0
        self.clears = 0

    def state_id(self, states):
        key = frozenset(states)
        if key not in self.ids:
            self.ids[key] = len(self.sets)
            self.sets.append(key)
        return self.ids[key]

    def start(self, text):
        states, _ = nfa_expand(self.edges, {self.nfa_start}, text, 0)
        return self.state_id(states)

    def clear(self):
        self.sets = []
        self.ids = {}
        self.cache = {}
        self.clears += 1

    def next_state(self, sid, ch, text, indx):
        at_end = at_anchor("$", text, indx)
        key = (sid, ch, at_end)
        if key in self.cache:
            self.hits += 1
            return self.cache[key]
        self.misses += 1
        current = self.sets[sid]
        if len(self.sets) >= self.max_dfa_states:
            self.clear()
            sid = self.state_id(current)
        moved = nfa_step(self.edges, current, ch)
        if self.search:
            moved.add(self.nfa_start)
        states, _ = nfa_expand(self.edges, moved, text, indx)
        nid = self.state_id(states)
        self.cache[(sid, ch, at_end)] = nid
        return nid

    def is_match(self, sid):
        return self.end in self.sets[sid]


def dfa_run(
    pattern, text, max_dfa_states=MAX_DFA_STATES, max_states=MAX_STATES, search=False
):
    edges, start, end = compile_nfa(pattern, max_states)
    dfa = LazyDFA(edges, start, end, max_dfa_states, search)
    sid = dfa.start(text)
    for indx, ch in enumerate(text):
        if search and dfa.is_match(sid):
            return True, dfa
        sid = dfa.next_state(sid, ch, text, indx + 1)
        if not dfa.sets[sid]:
            break
    return dfa.is_match(sid), dfa


def search_dfa(pattern, text):
    matched, _ = dfa_run(pattern, text, search=True)
    return matched


def fullmatch_dfa(pattern, text):
    matched, _ = dfa_run(pattern, text)
    return matched
