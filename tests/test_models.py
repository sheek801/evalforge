from __future__ import annotations

from datetime import datetime, timedelta, timezone

from evalforge.models import EvalResult, RunReport, ScoreOutcome


def _result(case_id, passed, score=1.0, error=None, scorer="s1"):
    scores = [] if error else [ScoreOutcome(scorer=scorer, score=score, passed=passed)]
    return EvalResult(
        case_id=case_id,
        input="x",
        output=None if error else "y",
        latency_ms=10.0,
        cost_usd=0.01,
        scores=scores,
        error=error,
    )


def test_result_passed_requires_all_scores_pass():
    r = EvalResult(
        case_id="1",
        input="x",
        output="y",
        latency_ms=1.0,
        scores=[
            ScoreOutcome(scorer="a", score=1.0, passed=True),
            ScoreOutcome(scorer="b", score=0.0, passed=False),
        ],
    )
    assert r.passed is False


def test_result_passed_false_with_no_scores():
    r = EvalResult(case_id="1", input="x", output="y", latency_ms=1.0)
    assert r.passed is False


def test_result_errored_never_passes_even_with_passing_scores():
    r = EvalResult(
        case_id="1",
        input="x",
        output=None,
        latency_ms=1.0,
        error="boom",
        scores=[ScoreOutcome(scorer="a", score=1.0, passed=True)],
    )
    assert r.passed is False


def test_run_report_aggregates():
    started = datetime.now(timezone.utc)
    finished = started + timedelta(seconds=2)
    report = RunReport(
        run_id="r1",
        suite_name="suite",
        provider="mock",
        started_at=started,
        finished_at=finished,
        results=[
            _result("1", True, score=1.0),
            _result("2", False, score=0.2),
            _result("3", False, error="timeout"),
        ],
    )
    assert report.n_cases == 3
    assert report.n_passed == 1
    assert report.n_errors == 1
    assert report.pass_rate == 1 / 3
    assert round(report.total_cost_usd, 4) == 0.03
    assert report.duration_s == 2.0

    by_scorer = report.by_scorer()
    assert len(by_scorer) == 1
    assert by_scorer[0].n == 2  # the errored case contributed no scores
    assert round(by_scorer[0].mean_score, 2) == 0.6

    assert {r.case_id for r in report.failures()} == {"2", "3"}


def test_run_report_empty_results_do_not_divide_by_zero():
    now = datetime.now(timezone.utc)
    report = RunReport(run_id="r", suite_name="s", provider="p", started_at=now, finished_at=now)
    assert report.pass_rate == 0.0
    assert report.mean_latency_ms == 0.0
    assert report.by_scorer() == []
