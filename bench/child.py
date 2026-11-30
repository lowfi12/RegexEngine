import json
import re
import sys
import time

from regex_engine.backtrack import search_backtrack
from regex_engine.dfa import dfa_run
from regex_engine.errors import CatastrophicBacktracking
from regex_engine.naive import naive_steps
from regex_engine.nfa import nfa_steps

NAIVE_MAX_STEPS = 5_000_000


def run_re(pattern, text):
    return re.search(pattern, text) is not None, None


def run_backtrack(pattern, text):
    return search_backtrack(pattern, text), None


def run_naive(pattern, text):
    return naive_steps(pattern, text, NAIVE_MAX_STEPS, search=True)


def run_nfa(pattern, text):
    return nfa_steps(pattern, text, search=True)


def run_dfa(pattern, text):
    matched, dfa = dfa_run(pattern, text, search=True)
    return matched, None


RUNNERS = {
    "re": run_re,
    "backtrack": run_backtrack,
    "naive": run_naive,
    "nfa": run_nfa,
    "dfa": run_dfa,
}

job = json.load(sys.stdin)
runner = RUNNERS[job["engine"]]
begin = time.perf_counter()
try:
    matched, steps = runner(job["pattern"], job["text"])
    status = "ok"
except CatastrophicBacktracking:
    matched, steps, status = None, NAIVE_MAX_STEPS, "gave up"
seconds = time.perf_counter() - begin
print(
    json.dumps(
        {"seconds": seconds, "steps": steps, "matched": matched, "status": status}
    )
)
