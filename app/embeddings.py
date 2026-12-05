"""Sentence Transformers if installed; otherwise a hashed bag-of-words fallback.
The fallback matches words, NOT meaning. Install sentence-transformers for semantic search."""
import hashlib
import os
import re
from functools import lru_cache

import numpy as np

DIM = 512


@lru_cache
def _model():
    if os.getenv("EMBEDDER") == "hash":
        return None
    try:
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer("all-MiniLM-L6-v2")
    except Exception:
        return None


def backend() -> str:
    return "minilm" if _model() else "hash"


def embed(text: str) -> np.ndarray:
    if _model():
        return _model().encode(text, normalize_embeddings=True).astype(np.float32)
    v = np.zeros(DIM, dtype=np.float32)
    for word in re.findall(r"[a-z][a-z0-9.+#]*", text.lower()):
        v[int(hashlib.md5(word.rstrip(".").encode()).hexdigest(), 16) % DIM] += 1
    v = np.log1p(v)
    n = np.linalg.norm(v)
    return v / n if n else v
