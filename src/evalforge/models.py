"""Core data types shared across providers, scorers, the runner, and reporting."""

from __future__ import annotations

import statistics
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class EvalCase(BaseModel):
    """A single input/expected-output pair to run through the system under test."""

    id: str
    input: Any
    expected: Any = None
    context: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)


class ScoreOutcome(BaseModel):
    """The result of running one scorer against one case's output."""

    scorer: str
    score: float = Field(ge=0.0, le=1.0)
    passed: bool
    reason: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)


class EvalResult(BaseModel):
    """Everything produced by running a single case through the provider and all scorers."""

    case_id: str
    input: Any
    output: str | None
    expected: Any = None
    tags: list[str] = Field(default_factory=list)
    latency_ms: float
    cost_usd: float = 0.0
    scores: list[ScoreOutcome] = Field(default_factory=list)
    error: str | None = None

    @property
    def passed(self) -> bool:
        """A case passes only if it ran without error and every scorer passed."""
        if self.error is not None:
            return False
        if not self.scores:
            return False
        return all(s.passed for s in self.scores)

    @property
    def mean_score(self) -> float | None:
        if not self.scores:
            return None
        return statistics.fmean(s.score for s in self.scores)


class ScorerSummary(BaseModel):
    """Aggregate stats for one scorer across a whole run."""

    scorer: str
    mean_score: float
    pass_rate: float
    n: int


class RunReport(BaseModel):
    """The full record of one evaluation run, suitable for JSON serialization."""

    run_id: str
    suite_name: str
    provider: str
    started_at: datetime
    finished_at: datetime
    results: list[EvalResult] = Field(default_factory=list)

    @property
    def n_cases(self) -> int:
        return len(self.results)

    @property
    def n_passed(self) -> int:
        return sum(1 for r in self.results if r.passed)

    @property
    def n_errors(self) -> int:
        return sum(1 for r in self.results if r.error is not None)

    @property
    def pass_rate(self) -> float:
        if not self.results:
            return 0.0
        return self.n_passed / self.n_cases

    @property
    def total_cost_usd(self) -> float:
        return sum(r.cost_usd for r in self.results)

    @property
    def mean_latency_ms(self) -> float:
        if not self.results:
            return 0.0
        return statistics.fmean(r.latency_ms for r in self.results)

    @property
    def duration_s(self) -> float:
        return (self.finished_at - self.started_at).total_seconds()

    def by_scorer(self) -> list[ScorerSummary]:
        """Per-scorer aggregates, in first-seen order."""
        names: list[str] = []
        buckets: dict[str, list[ScoreOutcome]] = {}
        for result in self.results:
            for outcome in result.scores:
                if outcome.scorer not in buckets:
                    buckets[outcome.scorer] = []
                    names.append(outcome.scorer)
                buckets[outcome.scorer].append(outcome)
        summaries = []
        for name in names:
            outcomes = buckets[name]
            summaries.append(
                ScorerSummary(
                    scorer=name,
                    mean_score=statistics.fmean(o.score for o in outcomes),
                    pass_rate=sum(1 for o in outcomes if o.passed) / len(outcomes),
                    n=len(outcomes),
                )
            )
        return summaries

    def failures(self) -> list[EvalResult]:
        return [r for r in self.results if not r.passed]
