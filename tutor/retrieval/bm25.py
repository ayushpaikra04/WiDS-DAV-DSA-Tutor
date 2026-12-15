"""Task 2: keyword search, built from scratch.

Level 1: tokenize + overlap_score  -> "how many question words appear in this chunk?"
Level 2: BM25                      -> the three common-sense rules, as a formula
Level 3: BM25 with a fast matrix version + tuning k1 and b (see task2 Level 3)
"""
from __future__ import annotations

import math
import re
from collections import Counter

import numpy as np

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "of", "to", "in", "on", "for",
    "and", "or", "it", "this", "that", "with", "as", "by", "at", "from", "we", "you", "i",
    "how", "what", "why", "when", "which", "do", "does", "can", "if", "then", "so", "its",
    "there", "their", "these", "those", "will", "would", "should", "into", "than", "not", "but",
    "me", "my", "our", "us", "use", "using",
}


# ----------------------------------------------------------------------------
# Level 1
# ----------------------------------------------------------------------------
def tokenize(text: str) -> list[str]:
    """Turn text into a list of lowercase word tokens."""
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOPWORDS]


def overlap_score(query_tokens: list[str], doc_tokens: list[str]) -> int:
    """The simplest possible search score: how many DISTINCT query words appear in the doc."""
    return len(set(query_tokens) & set(doc_tokens))



# ----------------------------------------------------------------------------
# Level 2
# ----------------------------------------------------------------------------
class BM25:
    """BM25 scoring over a list of tokenized documents."""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b

    def fit(self, docs_tokens: list[list[str]]) -> "BM25":
        """Precompute everything that does not depend on the query."""
        self.N = len(docs_tokens)
        self.doc_lens = np.array([len(doc) for doc in docs_tokens], dtype=float)
        self.avgdl = float(self.doc_lens.mean()) if self.N > 0 else 0.0
        self.tfs = [Counter(doc) for doc in docs_tokens]

        postings_lists: dict[str, tuple[list[int], list[int]]] = {}
        for i, counts in enumerate(self.tfs):
            for token, tf in counts.items():
                if token not in postings_lists:
                    postings_lists[token] = ([], [])
                postings_lists[token][0].append(i)
                postings_lists[token][1].append(tf)

        self.postings = {
            token: (np.array(idxs, dtype=np.int32), np.array(tfs, dtype=float))
            for token, (idxs, tfs) in postings_lists.items()
        }
        self.df = {token: len(idxs) for token, (idxs, _) in self.postings.items()}
        self.idf = {token: self._idf(df) for token, df in self.df.items()}
        self._norm = (
            self.k1 * (1.0 - self.b + self.b * (self.doc_lens / self.avgdl))
            if self.avgdl > 0
            else np.zeros(self.N)
        )
        return self

    def _idf(self, df: int) -> float:
        return math.log(1.0 + (self.N - df + 0.5) / (df + 0.5))

    def score(self, query_tokens: list[str]) -> np.ndarray:
        """Return an array of length N with the BM25 score of every document."""
        scores = np.zeros(self.N, dtype=float)
        if self.N == 0 or self.avgdl == 0:
            return scores

        for t in query_tokens:
            idf = self.idf.get(t)
            if idf is None:
                continue
            idxs, tfs = self.postings[t]
            scores[idxs] += idf * (tfs * (self.k1 + 1.0) / (tfs + self._norm[idxs]))
        return scores

    def top_k(self, query_tokens: list[str], k: int = 5) -> list[tuple[int, float]]:
        """Indices and scores of the k best documents, best first (ties: lower index first)."""
        scores = self.score(query_tokens)
        ranked = sorted(range(self.N), key=lambda i: (-scores[i], i))
        return [(i, float(scores[i])) for i in ranked[:k]]


# ----------------------------------------------------------------------------
# Wrapper used by the rest of the project (given)
# ----------------------------------------------------------------------------
class BM25Retriever:
    name = "bm25"

    def __init__(self, chunks, k1: float = 1.5, b: float = 0.75):
        self.chunks = chunks
        self.bm25 = BM25(k1, b).fit([tokenize(c.index_text()) for c in chunks])

    def search(self, query: str, k: int = 5):
        """Return [(chunk, score), ...] best first."""
        return [(self.chunks[i], s) for i, s in self.bm25.top_k(tokenize(query), k)]
