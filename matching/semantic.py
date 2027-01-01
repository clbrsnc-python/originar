"""Engine D: Local CPU semantic similarity (Sentence Transformers or TF-IDF cosine fallback)."""

from collections import Counter
from functools import lru_cache
import math

import numpy as np

from config import get_settings
from core.schemas import MatchMethod
from document.segmenter import SentenceSegment, tokenize_words
from matching.candidate_manager import CandidateMatch, SourceTextPassage


DEFAULT_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def _load_semantic_model(model_name: str = DEFAULT_MODEL_NAME):
    """Lazy-load SentenceTransformer on CPU; returns None if unavailable."""
    try:
        from sentence_transformers import SentenceTransformer

        return SentenceTransformer(model_name, device="cpu")
    except Exception:
        return None


def is_semantic_available() -> bool:
    """Return True when semantic matching is enabled (uses SentenceTransformers or TF-IDF fallback)."""
    return get_settings().enable_semantic


def _tfidf_cosine_matrix(doc_texts: list[str], src_texts: list[str]) -> np.ndarray:
    """Compute normalised TF-IDF cosine similarity matrix using numpy (no torch required)."""
    all_docs = [tokenize_words(t) for t in doc_texts + src_texts]
    n_total = len(all_docs)
    df: Counter[str] = Counter()
    for tokens in all_docs:
        df.update(set(tokens))

    vocab = {term: idx for idx, term in enumerate(df.keys())}
    if not vocab:
        return np.zeros((len(doc_texts), len(src_texts)))

    idf = np.array([math.log((1.0 + n_total) / (1.0 + df[term])) + 1.0 for term in vocab])
    mat = np.zeros((n_total, len(vocab)), dtype=np.float32)
    for row_i, tokens in enumerate(all_docs):
        if not tokens:
            continue
        tf = Counter(tokens)
        for term, count in tf.items():
            mat[row_i, vocab[term]] = count * idf[vocab[term]]

    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms[norms == 0.0] = 1.0
    mat = mat / norms

    n_doc = len(doc_texts)
    return np.matmul(mat[:n_doc], mat[n_doc:].T)


def find_semantic_matches(
    doc_sentences: list[SentenceSegment],
    source_passages: list[SourceTextPassage],
    cosine_threshold: float = 0.82,
    min_words: int = 8,
    batch_size: int = 32,
) -> tuple[list[CandidateMatch], str | None]:
    """Find potential semantic similarities on CPU; never marks confirmed plagiarism."""
    settings = get_settings()
    if not settings.enable_semantic:
        return [], "Semantic matching is disabled by configuration (ENABLE_SEMANTIC=false)."

    eligible_docs = [s for s in doc_sentences if s.word_count >= min_words]
    eligible_srcs = [sp for sp in source_passages if len(sp.passage_text.split()) >= min_words]
    if not eligible_docs or not eligible_srcs:
        return [], None

    doc_texts = [s.normalised_text for s in eligible_docs]
    src_texts = [sp.normalised_text or sp.passage_text for sp in eligible_srcs]

    model = _load_semantic_model()
    note: str | None = None
    if model is not None:
        doc_emb = model.encode(doc_texts, batch_size=batch_size, normalize_embeddings=True)
        src_emb = model.encode(src_texts, batch_size=batch_size, normalize_embeddings=True)
        sim_matrix = np.matmul(doc_emb, src_emb.T)
        effective_threshold = cosine_threshold
    else:
        sim_matrix = _tfidf_cosine_matrix(doc_texts, src_texts)
        effective_threshold = min(cosine_threshold, 0.48)

    matches: list[CandidateMatch] = []
    for i, sent in enumerate(eligible_docs):
        for j, sp in enumerate(eligible_srcs):
            cosine = float(sim_matrix[i, j])
            if cosine >= effective_threshold:
                matches.append(
                    CandidateMatch(
                        doc_sentence_index=sent.index,
                        doc_passage=sent.original_text,
                        doc_start_offset=sent.start_offset,
                        doc_end_offset=sent.end_offset,
                        doc_word_count=sent.word_count,
                        source_title=sp.source_title,
                        source_provider=sp.source_provider,
                        source_url=sp.source_url,
                        source_doi=sp.source_doi,
                        source_passage=sp.passage_text,
                        source_retrieved=sp.is_full_text_retrieved,
                        retrieved_at=sp.retrieved_at,
                        method=MatchMethod.SEMANTIC,
                        match_score=round(cosine * 100.0, 2),
                    )
                )

    return matches, note
