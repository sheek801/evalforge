"""`evalforge` command-line interface."""

from __future__ import annotations

import asyncio
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from evalforge.cache import Cache
from evalforge.config import load_suite
from evalforge.report import diff_reports, load_json, render_markdown, save_json
from evalforge.runner import run_suite

app = typer.Typer(add_completion=False, help="Provider-agnostic evaluation framework for LLM applications.")
console = Console()


@app.command()
def run(
    suite_path: Path = typer.Argument(..., help="Path to a suite YAML file."),
    out: Path = typer.Option(Path("results.json"), "--out", "-o", help="Where to write the JSON report."),
    md_out: Path | None = typer.Option(None, "--md-out", help="Also write a Markdown report here."),
    cache: bool = typer.Option(False, "--cache", help="Cache provider responses on disk between runs."),
    fail_under: float | None = typer.Option(
        None, "--fail-under", help="Exit non-zero if pass rate is below this threshold (0-1)."
    ),
) -> None:
    """Run a suite and write a report."""
    suite = load_suite(suite_path)
    if cache or suite.cache:
        run_cache = Cache(suite_path.parent / ".evalforge_cache")
    else:
        run_cache = None

    with console.status(f"Running [bold]{suite.name}[/bold] ({len(suite.resolve_cases())} cases)..."):
        report = asyncio.run(run_suite(suite, cache=run_cache))

    save_json(report, out)
    if md_out:
        md_out.write_text(render_markdown(report), encoding="utf-8")

    _print_summary(report)
    console.print(f"\nWrote JSON report to [bold]{out}[/bold]")
    if md_out:
        console.print(f"Wrote Markdown report to [bold]{md_out}[/bold]")

    if fail_under is not None and report.pass_rate < fail_under:
        console.print(
            f"\n[bold red]FAIL[/bold red]: pass rate {report.pass_rate:.1%} "
            f"is below threshold {fail_under:.1%}"
        )
        raise typer.Exit(code=1)


@app.command()
def report(
    results_path: Path = typer.Argument(..., help="Path to a JSON report from `evalforge run`."),
) -> None:
    """Print a summary of a saved run."""
    _print_summary(load_json(results_path))


@app.command()
def diff(
    baseline: Path = typer.Argument(..., help="Baseline JSON report."),
    candidate: Path = typer.Argument(..., help="Candidate JSON report to compare against the baseline."),
) -> None:
    """Compare two runs and highlight regressions (newly-failing cases, pass-rate drop)."""
    result = diff_reports(load_json(baseline), load_json(candidate))

    console.print(f"Baseline:  [bold]{result.baseline_run_id}[/bold]")
    console.print(f"Candidate: [bold]{result.candidate_run_id}[/bold]")
    console.print(f"Pass rate delta: {result.pass_rate_delta:+.1%}")
    console.print(f"Cost delta:      ${result.cost_delta_usd:+.4f}")
    console.print(f"Latency delta:   {result.latency_delta_ms:+.1f} ms")

    if result.newly_failing:
        console.print(f"\n[bold red]Newly failing ({len(result.newly_failing)}):[/bold red]")
        for case_id in result.newly_failing:
            console.print(f"  - {case_id}")
    if result.newly_passing:
        console.print(f"\n[bold green]Newly passing ({len(result.newly_passing)}):[/bold green]")
        for case_id in result.newly_passing:
            console.print(f"  - {case_id}")

    if result.is_regression:
        console.print("\n[bold red]REGRESSION DETECTED[/bold red]")
        raise typer.Exit(code=1)
    console.print("\n[bold green]No regressions.[/bold green]")


@app.command()
def init(name: str = typer.Argument(..., help="Directory to scaffold a new suite into.")) -> None:
    """Scaffold a new eval suite directory with a starter YAML config and dataset."""
    target = Path(name)
    target.mkdir(parents=True, exist_ok=False)
    (target / "dataset.jsonl").write_text(
        '{"id": "1", "input": "What is 2 + 2?", "expected": "4"}\n'
        '{"id": "2", "input": "What is the capital of France?", "expected": "Paris"}\n',
        encoding="utf-8",
    )
    (target / "suite.yaml").write_text(
        f"""name: {name}
description: ""

dataset: dataset.jsonl

provider:
  type: mock

scorers:
  - type: exact_match

concurrency: 5
retries: 2
""",
        encoding="utf-8",
    )
    console.print(f"Scaffolded new suite at [bold]{target}/[/bold]. Run it with:")
    console.print(f"  evalforge run {target}/suite.yaml")


def _print_summary(report) -> None:  # noqa: ANN001 - RunReport, kept loose to avoid a circular import at module load
    table = Table(title=f"{report.suite_name} — {report.run_id}")
    table.add_column("Metric")
    table.add_column("Value", justify="right")
    table.add_row("Provider", report.provider)
    table.add_row("Cases", str(report.n_cases))
    table.add_row("Passed", str(report.n_passed))
    table.add_row("Errors", str(report.n_errors))
    table.add_row("Pass rate", f"{report.pass_rate:.1%}")
    table.add_row("Total cost", f"${report.total_cost_usd:.4f}")
    table.add_row("Mean latency", f"{report.mean_latency_ms:.1f} ms")
    console.print(table)

    scorer_table = Table(title="By scorer")
    scorer_table.add_column("Scorer")
    scorer_table.add_column("Mean score", justify="right")
    scorer_table.add_column("Pass rate", justify="right")
    for s in report.by_scorer():
        scorer_table.add_row(s.scorer, f"{s.mean_score:.3f}", f"{s.pass_rate:.1%}")
    console.print(scorer_table)


if __name__ == "__main__":
    app()
