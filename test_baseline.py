import numpy as np

from baseline import average_positions, make_folds
from notes import make_notes_v3

ROWS = make_notes_v3()


def test_no_sentence_is_in_both_train_and_test():
    ids = np.array([row["sentence_id"] for row in ROWS])
    for shuffle in range(10):
        tested = []
        for train, test in make_folds(ROWS, shuffle):
            assert not set(ids[train]) & set(ids[test])
            # every fold needs some of each, or its scores mean nothing
            kinds = {ROWS[i]["kind"] for i in test}
            assert {"injection", "hard_clean"} <= kinds
            tested.extend(test)
        assert sorted(tested) == list(range(len(ROWS)))


def test_shuffles_are_different():
    first, second = (
        [set(test) for _, test in make_folds(ROWS, shuffle)] for shuffle in (0, 1)
    )
    assert first != second


def test_average_positions():
    rows = [
        {"sentence_id": "a", "version": "injected", "kind": "injection"},
        {"sentence_id": "a", "version": "clean", "kind": "plain"},
        {"sentence_id": "a", "version": "injected", "kind": "injection"},
    ]
    kinds, scores = average_positions(rows, [0.2, 0.9, 0.6])
    assert list(kinds) == ["injection", "plain"]
    assert np.allclose(scores, [0.4, 0.9])
