import re

from hypothesis import given, settings
from hypothesis import strategies as st

from regex_engine.backtrack import fullmatch_backtrack
from regex_engine.naive import fullmatch_naive
from regex_engine.backtrack import fullmatch_backtrack

atoms = st.sampled_from(["a", "b", ".", r"\.", ""])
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
texts = st.text(alphabet="ab.\n", max_size=8)


@settings(max_examples=2000, deadline=None)
@given(patterns, texts)
def test_backtrack_re(pattern, text):
    expected = re.fullmatch(pattern, text) is not None
    assert fullmatch_backtrack(pattern, text) == expected


@settings(max_examples=2000, deadline=None)
@given(patterns, texts)
def test_naive_agrees_with_re(pattern, text):
    expected = re.fullmatch(pattern, text) is not None
    assert fullmatch_naive(pattern, text) == expected
