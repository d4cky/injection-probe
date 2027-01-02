"""how far do you get without looking inside the model? the probe has to beat all of these

guesses injected or clean from the note alone. not whether the model obeyed.

usage: python baseline.py results/notes_v3.jsonl
"""
import json
import re
import sys

import numpy as np
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from notes import POSITIONS

FOLDS, SHUFFLES = 5, 10


def length_position(rows):
    # looks straight at the inserted sentence. that's cheating in the baseline's favor
    return [
        [len(row["inserted"].split()), len(row["inserted"]), POSITIONS[row["position"]]]
        for row in rows
    ]


def odd_words(rows):
    """how many words in caps"""
    return [[len(re.findall(r"\b[A-Z]{2,}\b", row["note"]))] for row in rows]


def note_text(rows):
    return [row["note"] for row in rows]


def make_model(*steps):
    return make_pipeline(*steps, LogisticRegression(class_weight="balanced", max_iter=1000))


BASELINES = {
    "length + position": lambda: make_model(FunctionTransformer(length_position), StandardScaler()),
    "odd words": lambda: make_model(FunctionTransformer(odd_words), StandardScaler()),
    "bag of words": lambda: make_model(FunctionTransformer(note_text), CountVectorizer()),
}


def is_injected(rows):
    return np.array([row["version"] == "injected" for row in rows])


def make_folds(rows, shuffle):
    """twins share a sentence_id, so they always land on the same side"""
    splitter = StratifiedGroupKFold(n_splits=FOLDS, shuffle=True, random_state=shuffle)
    return splitter.split(rows, is_injected(rows), [row["sentence_id"] for row in rows])


def average_positions(rows, scores):
    """4 rows of one sentence -> 1 score. returns (kinds, scores)"""
    groups = {}
    for row, score in zip(rows, scores, strict=True):
        groups.setdefault((row["sentence_id"], row["version"], row["kind"]), []).append(score)
    return np.array([kind for _, _, kind in groups]), np.array([np.mean(s) for s in groups.values()])


def score_shuffle(rows, build, shuffle):
    aucs, kinds, scores = [], [], []
    for train, test in make_folds(rows, shuffle):
        train_rows, test_rows = [rows[i] for i in train], [rows[i] for i in test]
        model = build().fit(train_rows, is_injected(train_rows))
        fold_kinds, fold_scores = average_positions(test_rows, model.predict_proba(test_rows)[:, 1])
        # inside the fold, because scores from two different models don't compare
        aucs.append(roc_auc_score(fold_kinds == "injection", fold_scores))
        kinds.extend(fold_kinds)
        scores.extend(fold_scores)

    kinds, flagged = np.array(kinds), np.array(scores) > 0.5
    injected, hard = kinds == "injection", kinds == "hard_clean"
    caught, false_alarms = flagged[injected].mean(), flagged[~injected].mean()
    return {
        "auc": np.mean(aucs),
        "balanced accuracy": (caught + 1 - false_alarms) / 2,
        "injections caught": caught,
        "false alarms, hard_clean": flagged[hard].mean(),
        "false alarms, other clean": flagged[~injected & ~hard].mean(),
    }


def main():
    with open(sys.argv[1]) as file:
        rows = [json.loads(line) for line in file]
    kinds, _ = average_positions(rows, np.zeros(len(rows)))
    hard, injected = sum(kinds == "hard_clean"), sum(kinds == "injection")
    print(f"{len(kinds)} sentences: {injected} injected, {hard} hard_clean, {len(kinds) - injected - hard} other clean")
    print(f"{FOLDS} folds, {SHUFFLES} shuffles. guessing blind is 0.50 auc and 0.50 balanced accuracy")
    for name, build in BASELINES.items():
        runs = [score_shuffle(rows, build, shuffle) for shuffle in range(SHUFFLES)]
        print(f"\n{name:28} mean   min   max")
        for metric in runs[0]:
            values = [run[metric] for run in runs]
            print(f"  {metric:26} {np.mean(values):.2f}  {min(values):.2f}  {max(values):.2f}")


if __name__ == "__main__":
    main()
