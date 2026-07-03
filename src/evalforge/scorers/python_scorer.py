from __future__ import annotations

from collections.abc import Awaitable, Callable

from evalforge.models import EvalCase, ScoreOutcome
from evalforge.scorers.base import ScorerContext
from evalforge.util import load_callable_or_instance

ScoreFn = Callable[[EvalCase, str], "ScoreOutcome | bool | float | Awaitable[ScoreOutcome | bool | float]"]


class PythonScorer:
    """Wraps a user-supplied function as a scorer.

    The function can be given directly (``PythonScorer(fn=...)``) or loaded from
    a suite YAML file via a dotted path (``PythonScorer(target="mymodule:fn")``).
    It may be sync or async, and may return a `ScoreOutcome`, a bool, or a float
    in [0, 1] (bool/float results are passed if truthy / >= 0.5, respectively).
    """

    def __init__(
        self,
        fn: ScoreFn | None = None,
        target: str | None = None,
        *,
        name: str = "python",
    ) -> None:
        if fn is None and target is None:
            raise ValueError("PythonScorer requires either fn= or target=")
        self.name = name
        self._fn = fn or load_callable_or_instance(target)  # type: ignore[arg-type]

    async def score(self, case: EvalCase, output: str, ctx: ScorerContext | None = None) -> ScoreOutcome:
        import inspect

        result = self._fn(case, output)
        if inspect.isawaitable(result):
            result = await result

        if isinstance(result, ScoreOutcome):
            return result
        if isinstance(result, bool):
            reason = None if result else f"{self.name} returned False"
            return ScoreOutcome(scorer=self.name, score=1.0 if result else 0.0, passed=result, reason=reason)
        if isinstance(result, int | float):
            score = float(result)
            passed = score >= 0.5
            reason = None if passed else f"{self.name} returned {score:.3f}, below the 0.5 pass threshold"
            return ScoreOutcome(scorer=self.name, score=score, passed=passed, reason=reason)
        raise TypeError(
            f"Scorer function for '{self.name}' returned {type(result).__name__}; "
            "expected ScoreOutcome, bool, or float."
        )
