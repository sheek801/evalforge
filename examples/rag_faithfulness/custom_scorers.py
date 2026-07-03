"""A custom scorer that measures faithfulness to the retrieved source passage,
as opposed to similarity to the gold expected answer. This is a distinct
failure mode from "wrong answer": an output can be *unfaithful* (fabricating
detail not present in `reference_context`) even when it happens to land close
to the expected text, and it can be faithful-but-incomplete too. Real RAG
eval suites (e.g. RAGAS) track this as a separate metric for exactly that
reason -- see docs/architecture.md for more on why scorers stay orthogonal.
"""

from __future__ import annotations

from evalforge.models import EvalCase
from evalforge.util import tfidf_cosine_similarity


def faithfulness_score(case: EvalCase, output: str) -> float:
    reference = str(case.context.get("reference_context", ""))
    if not reference.strip():
        return 1.0  # nothing to check faithfulness against
    return tfidf_cosine_similarity(reference, output)
