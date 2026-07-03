"""YAML suite configuration: the on-disk format for `evalforge run suite.yaml`."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, PrivateAttr, model_validator

from evalforge.models import EvalCase


class ComponentConfig(BaseModel):
    """A `type: ...` block plus arbitrary constructor kwargs, e.g. a provider or scorer."""

    type: str
    model_config = {"extra": "allow"}

    def params(self) -> dict[str, Any]:
        return {k: v for k, v in self.model_dump().items() if k != "type"}


class EvalSuiteConfig(BaseModel):
    name: str
    description: str = ""
    dataset: str | None = None
    cases: list[EvalCase] = Field(default_factory=list)
    provider: ComponentConfig
    scorers: list[ComponentConfig]
    judge: ComponentConfig | None = None
    concurrency: int = 5
    retries: int = 2
    cache: bool = False

    # populated by load_suite(); not part of the on-disk schema
    _base_dir: Path | None = PrivateAttr(default=None)

    @model_validator(mode="after")
    def _require_cases_or_dataset(self) -> EvalSuiteConfig:
        if not self.cases and not self.dataset:
            raise ValueError("Suite config must set either 'cases' (inline) or 'dataset' (a path).")
        return self

    def resolve_cases(self) -> list[EvalCase]:
        if self.cases:
            return self.cases
        assert self.dataset is not None and self._base_dir is not None
        return load_jsonl_cases(self._base_dir / self.dataset)


def load_jsonl_cases(path: Path) -> list[EvalCase]:
    cases = []
    with open(path, encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: invalid JSON — {exc}") from exc
            cases.append(EvalCase.model_validate(record))
    return cases


def load_suite(path: str | Path) -> EvalSuiteConfig:
    path = Path(path)
    with open(path, encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    suite = EvalSuiteConfig.model_validate(raw)
    suite._base_dir = path.parent
    return suite
