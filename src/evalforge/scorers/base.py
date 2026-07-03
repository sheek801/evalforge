"""Scorer protocol: anything that can judge one case's output."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from evalforge.models import EvalCase, ScoreOutcome
from evalforge.providers.base import Provider


class ScorerContext:
    """Optional services a scorer may need beyond the case + output.

    Kept separate from the case itself so scorers stay pure functions of
    (case, output, context) rather than reaching into the runner's internals.
    """

    def __init__(self, judge_provider: Provider | None = None) -> None:
        self.judge_provider = judge_provider


@runtime_checkable
class Scorer(Protocol):
    name: str

    async def score(
        self, case: EvalCase, output: str, ctx: ScorerContext | None = None
    ) -> ScoreOutcome: ...
