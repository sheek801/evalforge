"""Runs the checked-in examples for real and asserts on their actual results,
not just that they don't crash. These are the repo's own eval suites eating
its own dog food -- if a refactor changes scoring behavior in a way that
breaks the story the examples tell, this is what should catch it.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from evalforge.config import load_suite
from evalforge.report import diff_reports
from evalforge.runner import run_suite

EXAMPLES_DIR = Path(__file__).parent.parent / "examples"


@pytest.mark.asyncio
async def test_rag_faithful_pipeline_passes_every_case():
    suite = load_suite(EXAMPLES_DIR / "rag_faithfulness" / "suite_faithful.yaml")
    report = await run_suite(suite)
    assert report.pass_rate == 1.0, report.failures()


@pytest.mark.asyncio
async def test_rag_hallucinating_pipeline_regresses_on_exactly_the_fabricated_cases():
    faithful_suite = load_suite(EXAMPLES_DIR / "rag_faithfulness" / "suite_faithful.yaml")
    hallucinating_suite = load_suite(EXAMPLES_DIR / "rag_faithfulness" / "suite_hallucinating.yaml")

    faithful_report = await run_suite(faithful_suite)
    hallucinating_report = await run_suite(hallucinating_suite)

    diff = diff_reports(faithful_report, hallucinating_report)
    assert diff.is_regression is True
    assert set(diff.newly_failing) == {"storage-limit", "api-rate-limit", "pricing"}


@pytest.mark.asyncio
async def test_summarization_lead_sentence_passes_format_scorers():
    suite = load_suite(EXAMPLES_DIR / "summarization_quality" / "suite_lead_sentence.yaml")
    report = await run_suite(suite)
    by_scorer = {s.scorer: s for s in report.by_scorer()}
    assert by_scorer["no_filler_preamble"].pass_rate == 1.0


@pytest.mark.asyncio
async def test_summarization_verbose_fails_format_scorers_but_not_all_content_scores():
    suite = load_suite(EXAMPLES_DIR / "summarization_quality" / "suite_verbose.yaml")
    report = await run_suite(suite)
    by_scorer = {s.scorer: s for s in report.by_scorer()}

    assert by_scorer["no_filler_preamble"].pass_rate == 0.0
    assert by_scorer["is_concise"].pass_rate == 0.0
    # The whole point of this example: semantic_similarity alone doesn't
    # catch this failure mode as reliably as the format scorers do.
    assert by_scorer["semantic_similarity"].pass_rate > by_scorer["is_concise"].pass_rate
