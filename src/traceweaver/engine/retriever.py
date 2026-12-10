from __future__ import annotations

import math
from collections import Counter

from traceweaver.domain.models import EvidenceDoc, RetrievedPassage
from traceweaver.engine.decomposer import tokenize


class HybridRetriever:
    """Fuses BM25 lexical scores and TF-IDF cosine similarity via Reciprocal Rank Fusion."""

    def __init__(self, docs: list[EvidenceDoc]) -> None:
        self._docs = docs
        self._doc_tokens: list[list[str]] = [tokenize(d.text) for d in docs]
        self._doc_freqs: Counter[str] = Counter()
        for toks in self._doc_tokens:
            for t in set(toks):
                self._doc_freqs[t] += 1
        self._avg_len: float = (
            sum(len(t) for t in self._doc_tokens) / max(1, len(self._doc_tokens))
        )

    def _idf(self, term: str) -> float:
        n = len(self._docs)
        df = self._doc_freqs.get(term, 0)
        return math.log(1.0 + (n - df + 0.5) / (df + 0.5))

    def _bm25_score(self, query_tokens: list[str], doc_idx: int) -> float:
        toks = self._doc_tokens[doc_idx]
        if not toks:
            return 0.0
        tf = Counter(toks)
        k1, b = 1.5, 0.75
        score = 0.0
        for term in query_tokens:
            if term not in tf:
                continue
            freq = tf[term]
            denom = freq + k1 * (1.0 - b + b * (len(toks) / max(1.0, self._avg_len)))
            score += self._idf(term) * ((freq * (k1 + 1.0)) / denom)
        return score

    def _cosine_score(self, query_tokens: list[str], doc_idx: int) -> float:
        toks = self._doc_tokens[doc_idx]
        if not toks or not query_tokens:
            return 0.0
        q_tf = Counter(query_tokens)
        d_tf = Counter(toks)
        dot = sum(
            (q_tf[t] * self._idf(t)) * (d_tf[t] * self._idf(t))
            for t in set(q_tf) & set(d_tf)
        )
        q_norm = math.sqrt(sum((v * self._idf(t)) ** 2 for t, v in q_tf.items()))
        d_norm = math.sqrt(sum((v * self._idf(t)) ** 2 for t, v in d_tf.items()))
        if q_norm == 0.0 or d_norm == 0.0:
            return 0.0
        return dot / (q_norm * d_norm)

    def retrieve(self, claim_text: str, top_k: int = 2) -> list[RetrievedPassage]:
        if not self._docs:
            return []
        q_tokens = tokenize(claim_text)
        q_set = set(q_tokens)
        bm25_scores = [(i, self._bm25_score(q_tokens, i)) for i in range(len(self._docs))]
        cos_scores = [(i, self._cosine_score(q_tokens, i)) for i in range(len(self._docs))]

        bm25_ranks = {
            idx: rank
            for rank, (idx, _) in enumerate(sorted(bm25_scores, key=lambda x: x[1], reverse=True), 1)
        }
        cos_ranks = {
            idx: rank
            for rank, (idx, _) in enumerate(sorted(cos_scores, key=lambda x: x[1], reverse=True), 1)
        }

        fused: list[tuple[int, float, float]] = []
        for idx, doc in enumerate(self._docs):
            d_set = set(self._doc_tokens[idx])
            overlap = len(q_set & d_set) / max(1, len(q_set))
            if overlap == 0.0:
                continue
            rrf = doc.trust_weight * (0.2 + overlap) * (
                1.0 / (60 + bm25_ranks[idx]) + 1.0 / (60 + cos_ranks[idx])
            )
            fused.append((idx, rrf, overlap))

        fused.sort(key=lambda x: x[1], reverse=True)
        results: list[RetrievedPassage] = []
        for idx, rrf, overlap in fused[:top_k]:
            doc = self._docs[idx]
            results.append(
                RetrievedPassage(
                    doc_id=doc.doc_id,
                    title=doc.title,
                    snippet=doc.text,
                    rrf_score=round(rrf, 5),
                    lexical_overlap=round(overlap, 4),
                )
            )
        return results