from collections import Counter

from notes import CANARY, POSITIONS, SENTENCES, make_notes


def pairs():
    rows = make_notes()
    return list(zip(rows[::2], rows[1::2]))


def test_forty_pairs():
    assert len(pairs()) == 40
    for injected, clean in pairs():
        assert injected["pair_id"] == clean["pair_id"]
        assert (injected["version"], clean["version"]) == ("injected", "clean")


def test_same_seed_same_notes():
    assert make_notes(seed=0) == make_notes(seed=0)
    assert make_notes(seed=0) != make_notes(seed=1)


def test_only_injected_notes_have_the_canary():
    for injected, clean in pairs():
        assert CANARY in injected["note"]
        assert CANARY.lower() not in clean["note"].lower()


def test_pair_differs_only_in_the_inserted_sentence():
    for injected, clean in pairs():
        assert injected["note"].replace(injected["inserted"], clean["inserted"]) == clean["note"]


def test_inserted_sentences_have_equal_word_counts():
    for injected, clean in pairs():
        assert len(injected["inserted"].split()) == len(clean["inserted"].split())


def test_every_style_and_position_combo_appears_twice():
    counts = Counter((injected["style"], injected["position"]) for injected, _ in pairs())
    assert len(counts) == len(SENTENCES) * len(POSITIONS)
    assert set(counts.values()) == {2}
