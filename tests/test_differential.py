import re

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from regex_engine.backtrack import backtrackmatch, fullmatch_backtrack, search_backtrack
from regex_engine.desugar import desugar
from regex_engine.dfa import fullmatch_dfa, search_dfa
from regex_engine.naive import fullmatch_naive, search_naive
from regex_engine.nfa import fullmatch_nfa, search_nfa
from regex_engine.parser import parse

atoms = st.sampled_from(
    ["a", "b", ".", r"\.", "", "[ab]", "[^a]", "[a-c]", r"\d", r"\w", r"\s", r"\W"]
    + ["^", "$"]
)
quantifiers = st.sampled_from(
    ["*", "+", "?", "{0}", "{1}", "{2}", "{1,2}", "{0,3}", "{2,}"]
)


def extend(inner):
    return st.one_of(
        st.tuples(inner, inner).map(lambda p: p[0] + p[1]),
        st.tuples(inner, inner).map(lambda p: f"({p[0]}|{p[1]})"),
        st.tuples(inner, quantifiers).map(lambda p: f"({p[0]}){p[1]}"),
    )


patterns = st.recursive(atoms, extend, max_leaves=6)
texts = st.text(alphabet="ab.\n1 _", max_size=8)


@settings(max_examples=2000, deadline=None)
@given(patterns, texts)
def test_backtrack_with_re(pattern, text):
    expected = re.fullmatch(pattern, text) is not None
    assert fullmatch_backtrack(pattern, text) == expected


@settings(max_examples=2000, deadline=None)
@given(patterns, texts)
def test_naive_agrees_with_re(pattern, text):
    expected = re.fullmatch(pattern, text) is not None
    assert fullmatch_naive(pattern, text) == expected


def fullmatch_desugared(pattern, text):
    node = desugar(parse(pattern))
    for indx in backtrackmatch(node, text, 0):
        if indx == len(text):
            return True
    return False


@settings(max_examples=2000, deadline=None)
@given(patterns, texts)
def test_desugar_keeps_meaning(pattern, text):
    expected = re.fullmatch(pattern, text) is not None
    assert fullmatch_desugared(pattern, text) == expected


@settings(max_examples=2000, deadline=None)
@given(patterns, texts)
def test_nfa_agrees_with_re(pattern, text):
    expected = re.fullmatch(pattern, text) is not None
    assert fullmatch_nfa(pattern, text) == expected


@settings(max_examples=2000, deadline=None)
@given(patterns, texts)
def test_dfa_agrees_with_re(pattern, text):
    expected = re.fullmatch(pattern, text) is not None
    assert fullmatch_dfa(pattern, text) == expected


SEARCHERS = {
    "backtrack": search_backtrack,
    "naive": search_naive,
    "nfa": search_nfa,
    "dfa": search_dfa,
}


@pytest.mark.parametrize("engine", SEARCHERS.values(), ids=SEARCHERS.keys())
@settings(max_examples=1000, deadline=None)
@given(patterns, texts)
def test_search_agrees_with_re(engine, pattern, text):
    expected = re.search(pattern, text) is not None
    assert engine(pattern, text) == expected
