from __future__ import annotations

from evalforge.models import EvalCase, ScoreOutcome
from evalforge.scorers.base import ScorerContext


class ExactMatchScorer:
    """Passes iff the output equals `case.expected` (after optional normalization)."""

    def __init__(
        self, *, case_sensitive: bool = False, strip: bool = True, name: str = "exact_match"
    ) -> None:
        self.name = name
        self.case_sensitive = case_sensitive
        self.strip = strip

    def _normalize(self, text: str) -> str:
        if self.strip:
            text = text.strip()
        if not self.case_sensitive:
            text = text.lower()
        return text

    async def score(self, case: EvalCase, output: str, ctx: ScorerContext | None = None) -> ScoreOutcome:
        expected = str(case.expected) if case.expected is not None else ""
        matched = self._normalize(output) == self._normalize(expected)
        return ScoreOutcome(
            scorer=self.name,
            score=1.0 if matched else 0.0,
            passed=matched,
            reason=None if matched else f"expected {expected!r}, got {output!r}",
        )
