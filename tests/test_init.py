import regex_engine


def test_engines_importable_from_package():
    assert regex_engine.fullmatch_nfa("(a+)+b", "aab")
    assert regex_engine.search_dfa(r"\d+", "order 2026")


def test_all_names_exist():
    for name in regex_engine.__all__:
        assert hasattr(regex_engine, name)