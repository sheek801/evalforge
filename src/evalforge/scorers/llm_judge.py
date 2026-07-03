"""LLM-as-judge scorer: uses a (typically cheap/fast) model to grade another
model's output against the expected answer or a free-form rubric."""

from __future__ import annotations

import json
import re

from jinja2 import Template

from evalforge.models import EvalCase, ScoreOutcome
from evalforge.scorers.base import ScorerContext

DEFAULT_TEMPLATE = Template(
    """You are grading the output of an AI system for correctness and quality.

Task input:
{{ input }}

{% if expected -%}
Reference / expected answer:
{{ expected }}

{% endif -%}
{% if rubric -%}
Grading rubric:
{{ rubric }}

{% endif -%}
Candidate output to grade:
{{ output }}

Score the candidate output from 0.0 (completely wrong / unusable) to 1.0
(fully correct and high quality). Respond with ONLY a JSON object of the form:
{"score": <float between 0 and 1>, "reason": "<one sentence explanation>"}"""
)

_JSON_RE = re.compile(r"\{.*\}", re.DOTALL)


class LLMJudgeScorer:
    """Delegates grading to a Provider acting as the judge.

    The judge provider is not configured on the scorer itself — it's supplied
    at run time via `ScorerContext.judge_provider`, so the same suite config
    can swap judges (e.g. a cheap model in CI, a stronger one for a final gate)
    without touching the scorer definition.
    """

    def __init__(
        self,
        *,
        threshold: float = 0.7,
        rubric: str | None = None,
        template: Template | None = None,
        name: str = "llm_judge",
    ) -> None:
        self.name = name
        self.threshold = threshold
        self.rubric = rubric
        self.template = template or DEFAULT_TEMPLATE

    async def score(self, case: EvalCase, output: str, ctx: ScorerContext | None = None) -> ScoreOutcome:
        if ctx is None or ctx.judge_provider is None:
            raise ValueError(
                f"LLMJudgeScorer '{self.name}' requires a judge provider; "
                "pass one via ScorerContext(judge_provider=...) when running the suite."
            )

        prompt = self.template.render(
            input=case.input,
            expected=case.expected,
            rubric=self.rubric,
            output=output,
        )
        response = await ctx.judge_provider.generate(prompt)
        parsed = self._parse(response.output)
        score = max(0.0, min(1.0, float(parsed.get("score", 0.0))))
        return ScoreOutcome(
            scorer=self.name,
            score=score,
            passed=score >= self.threshold,
            reason=parsed.get("reason"),
            details={"judge_raw": response.output, "threshold": self.threshold},
        )

    @staticmethod
    def _parse(text: str) -> dict:
        match = _JSON_RE.search(text)
        if not match:
            return {"score": 0.0, "reason": f"judge did not return JSON: {text[:200]!r}"}
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            return {"score": 0.0, "reason": f"judge returned malformed JSON: {text[:200]!r}"}
