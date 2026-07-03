from __future__ import annotations

from evalforge.models import EvalCase, ScoreOutcome
from evalforge.scorers.base import ScorerContext


class SemanticSimilarityScorer:
    """Cosine similarity between output and `case.expected` over a TF-IDF vector space.

    This deliberately avoids a heavyweight embedding model dependency: TF-IDF +
    cosine similarity is a well-understood, dependency-light, fully offline
    baseline for "are these two texts about the same thing," and is good enough
    to catch paraphrased-but-wrong or off-topic outputs in CI without a network
    call. Swap in a real embedder via a `custom` scorer for production use.
    """

    def __init__(self, threshold: float = 0.5, *, name: str = "semantic_similarity") -> None:
        self.name = name
        self.threshold = threshold

    async def score(self, case: EvalCase, output: str, ctx: ScorerContext | None = None) -> ScoreOutcome:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity

        expected = str(case.expected or "")
        if not output.strip() or not expected.strip():
            return ScoreOutcome(
                scorer=self.name,
                score=0.0,
                passed=False,
                reason="empty output or expected text",
            )

        vectorizer = TfidfVectorizer()
        try:
            matrix = vectorizer.fit_transform([expected, output])
        except ValueError:
            # Both strings reduced to nothing after tokenization (e.g. pure punctuation).
            return ScoreOutcome(scorer=self.name, score=0.0, passed=False, reason="no shared vocabulary")

        # Clamp: floating-point error can push cosine similarity a hair past 1.0.
        similarity = max(0.0, min(1.0, float(cosine_similarity(matrix[0], matrix[1])[0][0])))
        passed = similarity >= self.threshold
        return ScoreOutcome(
            scorer=self.name,
            score=similarity,
            passed=passed,
            reason=None if passed else f"similarity {similarity:.3f} below threshold {self.threshold}",
            details={"threshold": self.threshold},
        )
