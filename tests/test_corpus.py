import pytest

from bench.corpus import CORPUS, labelled, run, scores
from regex_engine.parser import parse

# Raise these to what the detector reaches once the corpus is labelled,
# so a change that makes it worse fails the tests.
PRECISION_FLOOR = 0.0
RECALL_FLOOR = 0.0


@pytest.mark.parametrize("pattern", [pattern for pattern, _, _ in CORPUS])
def test_corpus_pattern_parses(pattern):
    parse(pattern)


def test_corpus_has_no_duplicates():
    patterns = [pattern for pattern, _, _ in CORPUS]
    assert len(patterns) == len(set(patterns))


def test_scores_counts_each_case():
    rows = [
        ("a", True, True),
        ("b", True, False),
        ("c", False, True),
        ("d", False, False),
    ]
    assert scores(rows) == (1, 1, 1, 0.5, 0.5)


def test_scores_with_nothing_flagged_or_vulnerable():
    assert scores([("a", False, False)]) == (0, 0, 0, 1.0, 1.0)


def test_corpus_precision_and_recall():
    if not labelled(CORPUS):
        pytest.skip("no patterns labelled yet")
    _, _, _, precision, recall = scores(run(CORPUS))
    assert precision >= PRECISION_FLOOR
    assert recall >= RECALL_FLOOR
