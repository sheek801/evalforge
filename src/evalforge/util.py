"""Small shared helpers: dynamic loading of user code referenced from YAML config."""

from __future__ import annotations

import importlib
from typing import Any


def load_callable_or_instance(target: str) -> Any:
    """Resolve a ``"module.submodule:attr"`` string to the object it names.

    Used for `type: custom` providers/scorers so a suite config can point at
    arbitrary user code without EvalForge needing to know about it in advance.
    """
    if ":" not in target:
        raise ValueError(
            f"Invalid target '{target}'. Expected 'module.path:attribute', e.g. 'myapp.evals:my_provider'."
        )
    module_name, attr_name = target.split(":", 1)
    module = importlib.import_module(module_name)
    obj = module
    for part in attr_name.split("."):
        obj = getattr(obj, part)
    return obj() if isinstance(obj, type) else obj


def tfidf_cosine_similarity(a: str, b: str) -> float:
    """Cosine similarity between two strings over a TF-IDF vector space fit on
    just the two of them. Shared by SemanticSimilarityScorer and by example/
    custom scorers that need a cheap, offline "are these about the same thing"
    check (e.g. RAG faithfulness-to-source-passage)."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    if not a.strip() or not b.strip():
        return 0.0
    vectorizer = TfidfVectorizer()
    try:
        matrix = vectorizer.fit_transform([a, b])
    except ValueError:
        return 0.0  # both strings reduced to nothing after tokenization
    similarity = float(cosine_similarity(matrix[0], matrix[1])[0][0])
    return max(0.0, min(1.0, similarity))  # clamp floating-point overshoot past 1.0
