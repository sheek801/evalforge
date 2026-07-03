"""Maps the `type` string in a suite's YAML config to a scorer constructor."""

from __future__ import annotations

from typing import Any

from evalforge.scorers.base import Scorer


def get_scorer(scorer_type: str, params: dict[str, Any]) -> Scorer:
    if scorer_type == "exact_match":
        from evalforge.scorers.exact_match import ExactMatchScorer

        return ExactMatchScorer(**params)
    if scorer_type == "regex_match":
        from evalforge.scorers.regex_match import RegexMatchScorer

        return RegexMatchScorer(**params)
    if scorer_type == "semantic_similarity":
        from evalforge.scorers.semantic_similarity import SemanticSimilarityScorer

        return SemanticSimilarityScorer(**params)
    if scorer_type == "llm_judge":
        from evalforge.scorers.llm_judge import LLMJudgeScorer

        return LLMJudgeScorer(**params)
    if scorer_type == "python":
        from evalforge.scorers.python_scorer import PythonScorer

        return PythonScorer(**params)

    raise ValueError(
        f"Unknown scorer type '{scorer_type}'. Expected one of: "
        "exact_match, regex_match, semantic_similarity, llm_judge, python."
    )
