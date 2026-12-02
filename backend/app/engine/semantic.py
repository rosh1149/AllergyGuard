"""Semantic ingredient matching using dense embeddings (SentenceTransformer) or a built-in
NumPy subword/word TF-IDF cosine-similarity index fallback.

Safety invariant:
  Semantic similarity is NEVER proof of allergen equivalence or absence.
  - A semantic match that links to an allergen (above threshold and margin) may surface a
    cautious finding with `method="semantic"` and `needs_confirmation=True`.
  - A semantic match that leads to a harmless ingredient, or is ambiguous / below threshold,
    is NEVER accepted as resolved: it stays `unresolved` (`method="none"`) with `suggestion`
    and `candidates` populated for manual user confirmation.
"""

from __future__ import annotations

import logging
import re
import threading
from dataclasses import dataclass, field
from typing import Protocol

import numpy as np

from app.core.config import get_settings
from app.engine.knowledge import KnowledgeBase

log = logging.getLogger(__name__)

_WORD_RE = re.compile(r"[a-z0-9]+")


@dataclass(frozen=True)
class SemanticCandidate:
    phrase: str
    score: float
    concept_slug: str | None = None


@dataclass
class SemanticMatch:
    query: str
    matched_phrase: str | None
    concept_slug: str | None
    score: float
    second_score: float
    backend: str  # "sentence_transformers" | "tfidf_ngram" | "disabled"
    match_status: str  # "semantic" | "unverified_candidate" | "none"
    needs_confirmation: bool
    candidates: list[SemanticCandidate] = field(default_factory=list)
    explanation: str = ""


class _Encoder(Protocol):
    name: str

    def encode(self, texts: list[str]) -> np.ndarray: ...


class _TfidfNgramEncoder:
    """Lightweight, deterministic ML vectorizer combining word unigrams/bigrams and
    character 3-5 n-grams with IDF weighting and L2 normalization.
    Requires only NumPy (no PyTorch/GPU) and runs in <2 ms per query.
    """

    name = "tfidf_ngram"

    def __init__(self, corpus: list[str]) -> None:
        self.vocab: dict[str, int] = {}
        doc_freq: dict[str, int] = {}
        tokenized: list[list[str]] = []
        for doc in corpus:
            feats = self._features(doc)
            tokenized.append(feats)
            for f in set(feats):
                doc_freq[f] = doc_freq.get(f, 0) + 1

        n_docs = max(len(corpus), 1)
        self.oov_idf = float(np.log(1.0 + n_docs) + 1.0)
        self.vocab = {f: idx for idx, f in enumerate(sorted(doc_freq))}
        self.idf = np.zeros(len(self.vocab), dtype=np.float32)
        for f, idx in self.vocab.items():
            # Smooth IDF
            self.idf[idx] = float(np.log((1.0 + n_docs) / (1.0 + doc_freq[f])) + 1.0)

    @staticmethod
    def _features(text: str) -> list[str]:
        words = _WORD_RE.findall(text.lower())
        feats: list[str] = []
        for w in words:
            feats.append(f"w:{w}")
            # Weight whole words higher than individual char n-grams
            feats.append(f"w:{w}")
            padded = f"^{w}$"
            for n in (3, 4, 5):
                if len(padded) >= n:
                    for i in range(len(padded) - n + 1):
                        feats.append(f"c{n}:{padded[i : i + n]}")
        for i in range(len(words) - 1):
            feats.append(f"bg:{words[i]}_{words[i + 1]}")
        return feats

    def encode(self, texts: list[str]) -> np.ndarray:
        dim = len(self.vocab)
        if dim == 0 or not texts:
            return np.zeros((len(texts), max(dim, 1)), dtype=np.float32)
        mat = np.zeros((len(texts), dim), dtype=np.float32)
        oov_sq = np.zeros((len(texts), 1), dtype=np.float32)
        for row, text in enumerate(texts):
            counts: dict[int, float] = {}
            oov_counts: dict[str, float] = {}
            for f in self._features(text):
                idx = self.vocab.get(f)
                if idx is not None:
                    counts[idx] = counts.get(idx, 0.0) + 1.0
                else:
                    oov_counts[f] = oov_counts.get(f, 0.0) + 1.0
            for idx, cnt in counts.items():
                mat[row, idx] = (1.0 + float(np.log(cnt))) * self.idf[idx]
            if oov_counts:
                oov_sq[row, 0] = sum(((1.0 + float(np.log(cnt))) * self.oov_idf) ** 2 for cnt in oov_counts.values())
        norms = np.sqrt(np.sum(mat * mat, axis=1, keepdims=True) + oov_sq)
        norms[norms == 0.0] = 1.0
        return mat / norms


class _SentenceTransformerEncoder:
    """Optional dense transformer embedding backend (e.g. all-MiniLM-L6-v2)."""

    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer

        self.name = "sentence_transformers"
        self._model = SentenceTransformer(model_name, device="cpu")

    def encode(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, 384), dtype=np.float32)
        vecs = self._model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return np.asarray(vecs, dtype=np.float32)


_st_cache: dict[str, _SentenceTransformerEncoder | None] = {}
_st_lock = threading.Lock()


def _get_sentence_transformer(model_name: str) -> _SentenceTransformerEncoder | None:
    with _st_lock:
        if model_name in _st_cache:
            return _st_cache[model_name]
        try:
            enc = _SentenceTransformerEncoder(model_name)
            _st_cache[model_name] = enc
            return enc
        except Exception as exc:  # ImportError, OSError, offline HF hub, etc.
            log.info("SentenceTransformer '%s' unavailable (%s); using TF-IDF n-gram fallback.", model_name, exc)
            _st_cache[model_name] = None
            return None


class SemanticIndex:
    """Cached embedding index over all known ingredient aliases and allergen terms in a KnowledgeBase."""

    def __init__(self, kb: KnowledgeBase, backend_pref: str, model_name: str) -> None:
        phrase_to_slug: dict[str, str | None] = {}
        for alias, slug in kb.alias_to_concept.items():
            phrase_to_slug.setdefault(alias, slug)
        for term, _, _ in kb._synonyms:
            phrase_to_slug.setdefault(term, None)

        self.phrases: tuple[str, ...] = tuple(sorted(phrase_to_slug))
        self.slugs: tuple[str | None, ...] = tuple(phrase_to_slug[p] for p in self.phrases)

        encoder: _Encoder | None = None
        if backend_pref in ("auto", "sentence_transformers"):
            encoder = _get_sentence_transformer(model_name)
        if encoder is None:
            encoder = _TfidfNgramEncoder(list(self.phrases))

        self.encoder = encoder
        self.backend_name = encoder.name
        self.matrix = encoder.encode(list(self.phrases)) if self.phrases else np.zeros((0, 1), dtype=np.float32)

    def query(
        self,
        text: str,
        *,
        threshold: float,
        candidate_threshold: float,
        margin: float,
        top_k: int = 3,
    ) -> SemanticMatch:
        clean_q = " ".join(_WORD_RE.findall(text.lower()))
        if not clean_q or len(self.phrases) == 0:
            return SemanticMatch(
                query=text,
                matched_phrase=None,
                concept_slug=None,
                score=0.0,
                second_score=0.0,
                backend=self.backend_name,
                match_status="none",
                needs_confirmation=False,
            )

        q_vec = self.encoder.encode([clean_q])[0]
        scores = self.matrix @ q_vec
        k = min(top_k, len(self.phrases))
        top_idx = np.argpartition(scores, -k)[-k:]
        top_idx = top_idx[np.argsort(scores[top_idx])[::-1]]

        candidates = [
            SemanticCandidate(
                phrase=self.phrases[i],
                score=round(float(scores[i]), 4),
                concept_slug=self.slugs[i],
            )
            for i in top_idx
            if float(scores[i]) >= candidate_threshold
        ]
        if not candidates:
            best_score = round(float(scores[top_idx[0]]), 4) if len(top_idx) else 0.0
            return SemanticMatch(
                query=text,
                matched_phrase=None,
                concept_slug=None,
                score=best_score,
                second_score=0.0,
                backend=self.backend_name,
                match_status="none",
                needs_confirmation=False,
                candidates=[],
            )

        best = candidates[0]
        second = candidates[1] if len(candidates) > 1 else None
        second_score = second.score if second else 0.0
        same_concept = (
            second is not None
            and best.concept_slug is not None
            and best.concept_slug == second.concept_slug
        )
        clear_lead = (best.score - second_score) >= margin or same_concept

        effective_threshold = max(threshold, 0.78) if self.backend_name == "sentence_transformers" else threshold
        if best.score >= effective_threshold and clear_lead:
            return SemanticMatch(
                query=text,
                matched_phrase=best.phrase,
                concept_slug=best.concept_slug,
                score=best.score,
                second_score=second_score,
                backend=self.backend_name,
                match_status="semantic",
                needs_confirmation=True,
                candidates=candidates,
                explanation=(
                    f"'{text}' semantically matched to '{best.phrase}' "
                    f"(cosine {best.score:.2f} via {self.backend_name}; please confirm)"
                ),
            )

        return SemanticMatch(
            query=text,
            matched_phrase=best.phrase,
            concept_slug=best.concept_slug,
            score=best.score,
            second_score=second_score,
            backend=self.backend_name,
            match_status="unverified_candidate",
            needs_confirmation=True,
            candidates=candidates,
            explanation=(
                f"'{text}' has unverified semantic candidate '{best.phrase}' "
                f"(cosine {best.score:.2f} via {self.backend_name}; manual confirmation required)"
            ),
        )


_index_lock = threading.Lock()


def get_semantic_index(kb: KnowledgeBase) -> SemanticIndex:
    """Return a cached SemanticIndex attached to this KnowledgeBase instance."""
    settings = get_settings()
    key = (settings.semantic_backend, settings.semantic_model_name)
    with _index_lock:
        cached = getattr(kb, "_semantic_index", None)
        cached_key = getattr(kb, "_semantic_index_key", None)
        if cached is None or cached_key != key:
            cached = SemanticIndex(kb, settings.semantic_backend, settings.semantic_model_name)
            kb._semantic_index = cached
            kb._semantic_index_key = key
        return cached


def semantic_match(kb: KnowledgeBase, text: str) -> SemanticMatch:
    settings = get_settings()
    if not settings.semantic_enabled:
        return SemanticMatch(
            query=text,
            matched_phrase=None,
            concept_slug=None,
            score=0.0,
            second_score=0.0,
            backend="disabled",
            match_status="none",
            needs_confirmation=False,
        )
    idx = get_semantic_index(kb)
    return idx.query(
        text,
        threshold=settings.semantic_threshold,
        candidate_threshold=settings.semantic_candidate_threshold,
        margin=settings.semantic_margin,
    )
