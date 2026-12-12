"""TF-IDF cosine similarity between the clauses of two agreements."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from .model import Clause
from .textnorm import typed_tokens

_DECIMALS = 9


@lru_cache(maxsize=4096)
def _tokenised(text: str) -> str:
    return " ".join(typed_tokens(text))


@dataclass(frozen=True)
class Similarity:
    """Cosine similarities, rounded so ties break identically on every platform.

    ``pair`` is old x new. ``split`` holds old[i] against the concatenation of new[j], new[j+1];
    ``merge`` holds the concatenation of old[i], old[i+1] against new[j].
    """

    pair: np.ndarray
    split: np.ndarray
    merge: np.ndarray


def _cosine(a, b) -> np.ndarray:
    return np.round((a @ b.T).toarray(), _DECIMALS)


def compute(old: list[Clause], new: list[Clause]) -> Similarity:
    """Fit one vectoriser on the union of both versions' clauses and compare them."""
    n, m = len(old), len(new)
    if n == 0 or m == 0:
        return Similarity(
            np.zeros((n, m)), np.zeros((n, max(m - 1, 0))), np.zeros((max(n - 1, 0), m))
        )
    vectorizer = TfidfVectorizer(
        preprocessor=_tokenised,
        tokenizer=str.split,
        token_pattern=None,
        lowercase=False,
        ngram_range=(1, 2),
        sublinear_tf=True,
    )
    vectorizer.fit([c.text for c in old] + [c.text for c in new])
    x_old = vectorizer.transform([c.text for c in old])
    x_new = vectorizer.transform([c.text for c in new])
    pair = _cosine(x_old, x_new)

    new_pairs = [f"{new[j].text} {new[j + 1].text}" for j in range(m - 1)]
    old_pairs = [f"{old[i].text} {old[i + 1].text}" for i in range(n - 1)]
    split = _cosine(x_old, vectorizer.transform(new_pairs)) if new_pairs else np.zeros((n, 0))
    merge = _cosine(vectorizer.transform(old_pairs), x_new) if old_pairs else np.zeros((0, m))
    return Similarity(pair=pair, split=split, merge=merge)
