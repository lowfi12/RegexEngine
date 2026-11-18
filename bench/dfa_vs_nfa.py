import time

from regex_engine.dfa import dfa_run, fullmatch_dfa
from regex_engine.nfa import fullmatch_nfa

PATTERN = "(a|b)*abb"


def best_time(engine, pattern, text, repeats=5):
    best = float("inf")
    for _ in range(repeats):
        begin = time.perf_counter()
        engine(pattern, text)
        best = min(best, time.perf_counter() - begin)
    return best


for n in (1_000, 10_000, 100_000):
    text = "ab" * (n // 2) + "abb"
    nfa = best_time(fullmatch_nfa, PATTERN, text)
    dfa = best_time(fullmatch_dfa, PATTERN, text)
    _, stats = dfa_run(PATTERN, text)
    print(
        f"n={n:>7}  nfa {nfa * 1000:8.1f} ms  dfa {dfa * 1000:7.1f} ms  "
        f"{nfa / dfa:5.1f}x faster  hits {stats.hits}  misses {stats.misses}"
    )
