"""Turn a RunReport into something a human (or CI) can act on: JSON for
machines, Markdown for humans, and a diff between two runs for regressions."""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel

from evalforge.models import RunReport


def save_json(report: RunReport, path: str | Path) -> None:
    Path(path).write_text(report.model_dump_json(indent=2), encoding="utf-8")


def load_json(path: str | Path) -> RunReport:
    return RunReport.model_validate_json(Path(path).read_text(encoding="utf-8"))


def render_markdown(report: RunReport) -> str:
    lines = [
        f"# EvalForge report — {report.suite_name}",
        "",
        f"- **Run ID:** `{report.run_id}`",
        f"- **Provider:** `{report.provider}`",
        f"- **Cases:** {report.n_cases} ({report.n_passed} passed, {report.n_errors} errored)",
        f"- **Pass rate:** {report.pass_rate:.1%}",
        f"- **Total cost:** ${report.total_cost_usd:.4f}",
        f"- **Mean latency:** {report.mean_latency_ms:.1f} ms",
        f"- **Duration:** {report.duration_s:.2f}s",
        "",
        "## By scorer",
        "",
        "| Scorer | Mean score | Pass rate | N |",
        "|---|---|---|---|",
    ]
    for s in report.by_scorer():
        lines.append(f"| {s.scorer} | {s.mean_score:.3f} | {s.pass_rate:.1%} | {s.n} |")

    failures = report.failures()
    if failures:
        lines += ["", f"## Failures ({len(failures)})", ""]
        for r in failures[:50]:
            reason = r.error or "; ".join(s.reason or "" for s in r.scores if not s.passed) or "unspecified"
            lines.append(f"- **{r.case_id}**: {reason}")
        if len(failures) > 50:
            lines.append(f"- ... and {len(failures) - 50} more")

    return "\n".join(lines) + "\n"


class RunDiff(BaseModel):
    baseline_run_id: str
    candidate_run_id: str
    newly_failing: list[str]
    newly_passing: list[str]
    pass_rate_delta: float
    cost_delta_usd: float
    latency_delta_ms: float

    @property
    def is_regression(self) -> bool:
        return bool(self.newly_failing) or self.pass_rate_delta < 0


def diff_reports(baseline: RunReport, candidate: RunReport) -> RunDiff:
    """Compare two runs of (presumably) the same suite and flag regressions.

    Matching is by `case_id`, so the two reports don't need identical case
    sets — cases present in only one run are simply ignored for the pass/fail
    comparison, which makes this safe to use across suite edits too.
    """
    baseline_by_id = {r.case_id: r for r in baseline.results}
    candidate_by_id = {r.case_id: r for r in candidate.results}
    shared_ids = set(baseline_by_id) & set(candidate_by_id)

    newly_failing = sorted(
        cid for cid in shared_ids if baseline_by_id[cid].passed and not candidate_by_id[cid].passed
    )
    newly_passing = sorted(
        cid for cid in shared_ids if not baseline_by_id[cid].passed and candidate_by_id[cid].passed
    )

    return RunDiff(
        baseline_run_id=baseline.run_id,
        candidate_run_id=candidate.run_id,
        newly_failing=newly_failing,
        newly_passing=newly_passing,
        pass_rate_delta=candidate.pass_rate - baseline.pass_rate,
        cost_delta_usd=candidate.total_cost_usd - baseline.total_cost_usd,
        latency_delta_ms=candidate.mean_latency_ms - baseline.mean_latency_ms,
    )
