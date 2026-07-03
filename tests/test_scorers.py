from __future__ import annotations

import pytest

from evalforge.models import EvalCase, ScoreOutcome
from evalforge.providers.base import ProviderResponse
from evalforge.scorers.base import ScorerContext
from evalforge.scorers.exact_match import ExactMatchScorer
from evalforge.scorers.llm_judge import LLMJudgeScorer
from evalforge.scorers.python_scorer import PythonScorer
from evalforge.scorers.regex_match import RegexMatchScorer
from evalforge.scorers.semantic_similarity import SemanticSimilarityScorer


@pytest.mark.asyncio
async def test_exact_match_case_insensitive_by_default():
    scorer = ExactMatchScorer()
    case = EvalCase(id="1", input="x", expected="Paris")
    outcome = await scorer.score(case, "  paris  ")
    assert outcome.passed is True
    assert outcome.score == 1.0


@pytest.mark.asyncio
async def test_exact_match_case_sensitive():
    scorer = ExactMatchScorer(case_sensitive=True)
    case = EvalCase(id="1", input="x", expected="Paris")
    outcome = await scorer.score(case, "paris")
    assert outcome.passed is False


@pytest.mark.asyncio
async def test_regex_match_uses_case_expected_when_no_static_pattern():
    scorer = RegexMatchScorer()
    case = EvalCase(id="1", input="x", expected="555-1234")
    assert (await scorer.score(case, "call 555-1234 now")).passed is True
    assert (await scorer.score(case, "no number here")).passed is False


@pytest.mark.asyncio
async def test_regex_match_treats_case_expected_as_literal_not_regex():
    """Expected values routinely contain regex metacharacters (price tags,
    emails, percentages) that must not be interpreted as a pattern."""
    scorer = RegexMatchScorer()
    case = EvalCase(id="1", input="x", expected="$9.99")
    assert (await scorer.score(case, "Nimbus Pro costs $9.99 per month")).passed is True
    assert (await scorer.score(case, "Nimbus Pro costs 9999 per month")).passed is False


@pytest.mark.asyncio
async def test_regex_match_ignorecase_flag():
    scorer = RegexMatchScorer(pattern="hello", flags="i")
    case = EvalCase(id="1", input="x")
    assert (await scorer.score(case, "HELLO world")).passed is True


@pytest.mark.asyncio
async def test_semantic_similarity_identical_text_scores_high():
    scorer = SemanticSimilarityScorer(threshold=0.5)
    case = EvalCase(id="1", input="x", expected="the cat sat on the mat")
    outcome = await scorer.score(case, "the cat sat on the mat")
    assert outcome.passed is True
    assert outcome.score > 0.99


@pytest.mark.asyncio
async def test_semantic_similarity_unrelated_text_scores_low():
    scorer = SemanticSimilarityScorer(threshold=0.5)
    case = EvalCase(id="1", input="x", expected="quantum mechanics and particle physics")
    outcome = await scorer.score(case, "a recipe for chocolate chip cookies")
    assert outcome.passed is False
    assert outcome.score < 0.5


@pytest.mark.asyncio
async def test_semantic_similarity_empty_output_fails_closed():
    scorer = SemanticSimilarityScorer()
    case = EvalCase(id="1", input="x", expected="something")
    outcome = await scorer.score(case, "")
    assert outcome.passed is False
    assert outcome.score == 0.0


@pytest.mark.asyncio
async def test_python_scorer_accepts_bool_float_and_score_outcome():
    async def returns_bool(case, output):
        return output == "yes"

    def returns_float(case, output):
        return 0.75

    def returns_outcome(case, output):
        return ScoreOutcome(scorer="custom", score=0.3, passed=False, reason="nope")

    case = EvalCase(id="1", input="x")

    bool_scorer = PythonScorer(fn=returns_bool, name="bool_scorer")
    assert (await bool_scorer.score(case, "yes")).passed is True

    float_scorer = PythonScorer(fn=returns_float, name="float_scorer")
    float_outcome = await float_scorer.score(case, "anything")
    assert float_outcome.score == 0.75
    assert float_outcome.passed is True  # >= 0.5

    outcome_scorer = PythonScorer(fn=returns_outcome, name="outcome_scorer")
    result = await outcome_scorer.score(case, "anything")
    assert result.reason == "nope"


@pytest.mark.asyncio
async def test_python_scorer_bool_and_float_failures_carry_a_reason():
    """A bare bool/float return has no room for context, but the report
    should still say *something* more useful than 'unspecified'."""
    case = EvalCase(id="1", input="x")

    bool_scorer = PythonScorer(fn=lambda case, output: False, name="format_check")
    bool_outcome = await bool_scorer.score(case, "bad output")
    assert bool_outcome.passed is False
    assert bool_outcome.reason is not None and "format_check" in bool_outcome.reason

    float_scorer = PythonScorer(fn=lambda case, output: 0.2, name="quality_check")
    float_outcome = await float_scorer.score(case, "bad output")
    assert float_outcome.passed is False
    assert float_outcome.reason is not None and "0.2" in float_outcome.reason


@pytest.mark.asyncio
async def test_python_scorer_rejects_unsupported_return_type():
    def returns_string(case, output):
        return "not-a-valid-return"

    scorer = PythonScorer(fn=returns_string)
    with pytest.raises(TypeError):
        await scorer.score(EvalCase(id="1", input="x"), "out")


@pytest.mark.asyncio
async def test_llm_judge_requires_judge_provider_in_context():
    scorer = LLMJudgeScorer()
    case = EvalCase(id="1", input="what is 2+2", expected="4")
    with pytest.raises(ValueError, match="judge provider"):
        await scorer.score(case, "4", ctx=None)


@pytest.mark.asyncio
async def test_llm_judge_parses_json_response_and_applies_threshold():
    class FakeJudge:
        name = "fake-judge"

        async def generate(self, prompt, *, context=None):
            return ProviderResponse(output='{"score": 0.9, "reason": "correct and concise"}')

    scorer = LLMJudgeScorer(threshold=0.7)
    ctx = ScorerContext(judge_provider=FakeJudge())
    case = EvalCase(id="1", input="what is 2+2", expected="4")
    outcome = await scorer.score(case, "4", ctx)
    assert outcome.passed is True
    assert outcome.score == 0.9
    assert outcome.reason == "correct and concise"


@pytest.mark.asyncio
async def test_llm_judge_handles_malformed_json_gracefully():
    class BadJudge:
        name = "bad-judge"

        async def generate(self, prompt, *, context=None):
            return ProviderResponse(output="I refuse to output JSON today.")

    scorer = LLMJudgeScorer()
    ctx = ScorerContext(judge_provider=BadJudge())
    case = EvalCase(id="1", input="x", expected="y")
    outcome = await scorer.score(case, "z", ctx)
    assert outcome.passed is False
    assert outcome.score == 0.0
