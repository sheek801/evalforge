from __future__ import annotations

import pytest
from pydantic import ValidationError

from evalforge.config import EvalSuiteConfig, load_suite


def test_component_config_params_excludes_type():
    from evalforge.config import ComponentConfig

    cfg = ComponentConfig(type="regex_match", pattern="abc", flags="i")
    assert cfg.params() == {"pattern": "abc", "flags": "i"}


def test_suite_requires_cases_or_dataset():
    with pytest.raises(ValidationError, match="cases.*dataset|dataset.*cases"):
        EvalSuiteConfig(
            name="s",
            provider={"type": "mock"},
            scorers=[{"type": "exact_match"}],
        )


def test_load_suite_from_yaml_with_dataset(tmp_path):
    (tmp_path / "dataset.jsonl").write_text(
        '{"id": "1", "input": "hi", "expected": "hey"}\n'
        '{"id": "2", "input": "bye", "expected": "later"}\n',
        encoding="utf-8",
    )
    (tmp_path / "suite.yaml").write_text(
        """
name: my-suite
dataset: dataset.jsonl
provider:
  type: mock
scorers:
  - type: exact_match
concurrency: 3
""",
        encoding="utf-8",
    )
    suite = load_suite(tmp_path / "suite.yaml")
    assert suite.name == "my-suite"
    assert suite.concurrency == 3
    cases = suite.resolve_cases()
    assert len(cases) == 2
    assert cases[0].id == "1"


def test_load_suite_inline_cases_skips_dataset_file(tmp_path):
    (tmp_path / "suite.yaml").write_text(
        """
name: inline-suite
cases:
  - id: "1"
    input: "hi"
    expected: "hey"
provider:
  type: mock
scorers:
  - type: exact_match
""",
        encoding="utf-8",
    )
    suite = load_suite(tmp_path / "suite.yaml")
    assert suite.resolve_cases()[0].input == "hi"


def test_load_jsonl_cases_raises_on_malformed_line(tmp_path):
    from evalforge.config import load_jsonl_cases

    bad_file = tmp_path / "bad.jsonl"
    bad_file.write_text('{"id": "1", "input": "ok"}\nnot json\n', encoding="utf-8")
    with pytest.raises(ValueError, match="invalid JSON"):
        load_jsonl_cases(bad_file)
