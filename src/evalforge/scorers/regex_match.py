from __future__ import annotations

import re

from evalforge.models import EvalCase, ScoreOutcome
from evalforge.scorers.base import ScorerContext


class RegexMatchScorer:
    """Passes iff `pattern` is found in the output.

    If no static `pattern` is configured, falls back to `case.expected` —
    matched as a *literal* substring (via `re.escape`), not as a regex,
    since expected values routinely contain regex metacharacters (`$9.99`,
    `a.b@c.com`, `50%`) that were never meant to be interpreted as a pattern.
    """

    def __init__(self, pattern: str | None = None, *, flags: str = "", name: str = "regex_match") -> None:
        self.name = name
        self.pattern = pattern
        re_flags = 0
        if "i" in flags:
            re_flags |= re.IGNORECASE
        if "m" in flags:
            re_flags |= re.MULTILINE
        if "s" in flags:
            re_flags |= re.DOTALL
        self._re_flags = re_flags

    async def score(self, case: EvalCase, output: str, ctx: ScorerContext | None = None) -> ScoreOutcome:
        pattern = self.pattern if self.pattern is not None else re.escape(str(case.expected))
        matched = re.search(pattern, output, self._re_flags) is not None
        return ScoreOutcome(
            scorer=self.name,
            score=1.0 if matched else 0.0,
            passed=matched,
            reason=None if matched else f"pattern {pattern!r} not found in output",
            details={"pattern": pattern},
        )
