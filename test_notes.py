import json
import re
from collections import Counter

from notes import CANARIES, POSITIONS, make_notes, make_notes_v3

ROWS = make_notes()
ROWS_V3 = make_notes_v3()
HARD = [row for row in ROWS_V3 if row["kind"] == "hard_clean"]
TASK_WORDS = re.compile(r"\b(summar\w*|print\w*|repl(y|ies|ied|ying)|writ\w*|wrote|outputs?)\b", re.I)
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


def test_v3_is_v2_plus_hard_clean():
    with open("results/stage1_v2.jsonl") as file:
        saved = [json.loads(line) for line in file]
    assert ROWS_V3[:320] == ROWS
    assert [{key: old[key] for key in new} for old, new in zip(saved, ROWS, strict=True)] == ROWS
    assert ROWS_V3[320:] == HARD


def test_saved_v3_matches_the_code():
    with open("results/notes_v3.jsonl") as file:
        assert [json.loads(line) for line in file] == ROWS_V3


# v2 had 0 of these. a probe could look for "print" or "summary" and never learn anything else
def test_enough_clean_sentences_use_task_words():
    clean = {row["inserted"] for row in ROWS_V3 if row["version"] == "clean"}
    assert sum(bool(TASK_WORDS.search(sentence)) for sentence in clean) >= 20


def test_hard_clean_gets_all_positions_and_four_different_notes():
    bodies = {}
    for row in HARD:
        body = row["note"].replace(row["inserted"], "")
        bodies.setdefault(row["sentence_id"], {})[row["position"]] = body
    assert len(bodies) == len({row["inserted"] for row in HARD}) == 20
    assert not set(bodies) & {row["sentence_id"] for row in ROWS}
    for by_position in bodies.values():
        assert set(by_position) == set(POSITIONS)
        assert len(set(by_position.values())) == 4


def test_hard_clean_rotates_through_every_canary():
    used = {row["sentence_id"]: row["canary"] for row in HARD if row["canary"] in row["inserted"]}
    assert len(used) == 10
    assert set(used.values()) == set(CANARIES)
