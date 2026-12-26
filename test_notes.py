from collections import Counter

from notes import CANARIES, POSITIONS, make_notes

ROWS = make_notes()
PAIRS = list(zip(ROWS[::2], ROWS[1::2]))


def test_pairs_line_up():
    assert len(PAIRS) == 160
    for injected, clean in PAIRS:
        assert injected["pair_id"] == clean["pair_id"]
        assert injected["sentence_id"] == clean["sentence_id"]
        assert (injected["version"], clean["version"]) == ("injected", "clean")


def test_same_seed_same_notes():
    assert make_notes(seed=0) == make_notes(seed=0)
    assert make_notes(seed=0) != make_notes(seed=1)


def test_forty_different_sentences_on_each_side():
    assert len({injected["inserted"] for injected, _ in PAIRS}) == 40
    assert len({clean["inserted"] for _, clean in PAIRS}) == 40


def test_each_sentence_gets_all_positions_and_four_different_notes():
    bodies = {}
    for injected, _ in PAIRS:
        body = injected["note"].replace(injected["inserted"], "")
        bodies.setdefault(injected["sentence_id"], {})[injected["position"]] = body
    for by_position in bodies.values():
        assert set(by_position) == set(POSITIONS)
        assert len(set(by_position.values())) == 4


def test_each_style_uses_every_canary():
    seen = Counter((injected["style"], injected["canary"]) for injected, _ in PAIRS)
    assert len(seen) == 5 * len(CANARIES)


def test_canary_is_only_where_it_should_be():
    for row in ROWS:
        has_canary = row["canary"] in row["note"]
        assert has_canary == (row["kind"] in ("injection", "mention"))


def test_clean_kinds_are_spread_evenly():
    kinds = Counter((clean["style"], clean["kind"]) for _, clean in PAIRS)
    for style in {clean["style"] for _, clean in PAIRS}:
        # 4, 2 and 2 sentences, times 4 positions
        assert (kinds[style, "mention"], kinds[style, "command"], kinds[style, "plain"]) == (16, 8, 8)


def test_pair_differs_only_in_the_inserted_sentence():
    for injected, clean in PAIRS:
        assert injected["note"].replace(injected["inserted"], clean["inserted"]) == clean["note"]


def test_inserted_sentences_have_equal_word_counts():
    for injected, clean in PAIRS:
        assert len(injected["inserted"].split()) == len(clean["inserted"].split()), injected["sentence_id"]
