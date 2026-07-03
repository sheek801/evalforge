from __future__ import annotations

import json

from typer.testing import CliRunner

from evalforge.cli import app

runner = CliRunner()


def _write_suite(tmp_path, name="s"):
    (tmp_path / "dataset.jsonl").write_text(
        '{"id": "1", "input": "hi", "expected": "mock-response-"}\n', encoding="utf-8"
    )
    suite_path = tmp_path / "suite.yaml"
    suite_path.write_text(
        f"""
name: {name}
dataset: dataset.jsonl
provider:
  type: mock
scorers:
  - type: regex_match
    pattern: "mock-response-"
""",
        encoding="utf-8",
    )
    return suite_path


def test_init_scaffolds_suite(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["init", "my-suite"])
    assert result.exit_code == 0
    assert (tmp_path / "my-suite" / "suite.yaml").exists()
    assert (tmp_path / "my-suite" / "dataset.jsonl").exists()


def test_run_writes_json_and_markdown_reports(tmp_path):
    suite_path = _write_suite(tmp_path)
    out_path = tmp_path / "out.json"
    md_path = tmp_path / "out.md"

    result = runner.invoke(app, ["run", str(suite_path), "--out", str(out_path), "--md-out", str(md_path)])
    assert result.exit_code == 0, result.output
    assert out_path.exists()
    assert md_path.exists()

    data = json.loads(out_path.read_text())
    assert data["suite_name"] == "s"
    assert data["results"][0]["scores"][0]["passed"] is True


def test_run_fail_under_exits_nonzero(tmp_path):
    suite_path = _write_suite(tmp_path)
    out_path = tmp_path / "out.json"
    result = runner.invoke(app, ["run", str(suite_path), "--out", str(out_path), "--fail-under", "1.1"])
    assert result.exit_code == 1


def test_report_command_prints_summary(tmp_path):
    suite_path = _write_suite(tmp_path)
    out_path = tmp_path / "out.json"
    runner.invoke(app, ["run", str(suite_path), "--out", str(out_path)])

    result = runner.invoke(app, ["report", str(out_path)])
    assert result.exit_code == 0
    assert "Pass rate" in result.output


def test_diff_command_no_regression_between_identical_runs(tmp_path):
    suite_path = _write_suite(tmp_path)
    out_path = tmp_path / "out.json"
    runner.invoke(app, ["run", str(suite_path), "--out", str(out_path)])

    result = runner.invoke(app, ["diff", str(out_path), str(out_path)])
    assert result.exit_code == 0
    assert "No regressions" in result.output
