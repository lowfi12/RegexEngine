from regex_engine.nfa import MAX_STATES, compile_nfa, nfa_expand, nfa_step

MAX_DFA_STATES = 10_000


class LazyDFA:
    def __init__(self, edges, start, end, max_dfa_states=MAX_DFA_STATES):
        self.edges = edges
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

    def start(self):
        states, _ = nfa_expand(self.edges, {self.nfa_start})
        return self.state_id(states)

    def clear(self):
        self.sets = []
        self.ids = {}
        self.cache = {}
        self.clears += 1

    def next_state(self, sid, ch):
        key = (sid, ch)
        if key in self.cache:
            self.hits += 1
            return self.cache[key]
        self.misses += 1
        current = self.sets[sid]
        if len(self.sets) >= self.max_dfa_states:
            self.clear()
            sid = self.state_id(current)
        states, _ = nfa_expand(self.edges, nfa_step(self.edges, current, ch))
        nid = self.state_id(states)
        self.cache[(sid, ch)] = nid
        return nid

    def is_match(self, sid):
        return self.end in self.sets[sid]


def dfa_run(pattern, text, max_dfa_states=MAX_DFA_STATES, max_states=MAX_STATES):
    edges, start, end = compile_nfa(pattern, max_states)
    dfa = LazyDFA(edges, start, end, max_dfa_states)
    sid = dfa.start()
    for ch in text:
        sid = dfa.next_state(sid, ch)
        if not dfa.sets[sid]:
            break
    return dfa.is_match(sid), dfa


def fullmatch_dfa(pattern, text):
    matched, _ = dfa_run(pattern, text)
    return matched
