from __future__ import annotations

from datetime import datetime, timedelta, timezone

from evalforge.models import EvalResult, RunReport, ScoreOutcome
from evalforge.report import diff_reports, load_json, render_markdown, save_json


def _report(run_id: str, results: list[EvalResult]) -> RunReport:
    started = datetime.now(timezone.utc)
    return RunReport(
        run_id=run_id,
        suite_name="suite",
        provider="mock",
        started_at=started,
        finished_at=started + timedelta(seconds=1),
        results=results,
    )


def _passing(case_id: str) -> EvalResult:
    return EvalResult(
        case_id=case_id,
        input="x",
        output="y",
        latency_ms=5.0,
        cost_usd=0.001,
        scores=[ScoreOutcome(scorer="s", score=1.0, passed=True)],
    )


def _failing(case_id: str) -> EvalResult:
    return EvalResult(
        case_id=case_id,
        input="x",
        output="y",
        latency_ms=5.0,
        cost_usd=0.001,
        scores=[ScoreOutcome(scorer="s", score=0.0, passed=False, reason="wrong")],
    )


def test_json_round_trip(tmp_path):
    report = _report("r1", [_passing("1"), _failing("2")])
    path = tmp_path / "report.json"
    save_json(report, path)
    loaded = load_json(path)
    assert loaded.run_id == "r1"
    assert loaded.pass_rate == report.pass_rate
    assert loaded.results[1].scores[0].reason == "wrong"


def test_markdown_report_includes_key_sections():
    report = _report("r1", [_passing("1"), _failing("2")])
    md = render_markdown(report)
    assert "# EvalForge report — suite" in md
    assert "Pass rate:" in md
    assert "## By scorer" in md
    assert "## Failures (1)" in md
    assert "**2**: wrong" in md


def test_diff_reports_detects_regression():
    baseline = _report("base", [_passing("1"), _passing("2"), _failing("3")])
    candidate = _report("cand", [_passing("1"), _failing("2"), _passing("3")])

    diff = diff_reports(baseline, candidate)
    assert diff.newly_failing == ["2"]
    assert diff.newly_passing == ["3"]
    assert diff.is_regression is True


def test_diff_reports_no_regression_when_pass_rate_holds_or_improves():
    baseline = _report("base", [_passing("1"), _failing("2")])
    candidate = _report("cand", [_passing("1"), _passing("2")])

    diff = diff_reports(baseline, candidate)
    assert diff.newly_failing == []
    assert diff.is_regression is False
    assert diff.pass_rate_delta > 0


def test_diff_reports_ignores_cases_not_shared_between_runs():
    baseline = _report("base", [_passing("1")])
    candidate = _report("cand", [_passing("1"), _failing("2")])  # "2" is new, not a regression

    diff = diff_reports(baseline, candidate)
    assert diff.newly_failing == []
