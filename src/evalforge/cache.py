"""Content-addressed disk cache for provider calls.

Re-running the same suite against the same provider is common — iterating on
scorers, diffing runs, or just re-executing CI on an unrelated change. Caching
provider responses by a hash of (provider name, input, context) keeps that
free of both cost and nondeterminism from live model calls.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from evalforge.providers.base import ProviderResponse


class Cache:
    def __init__(self, directory: str | Path = ".evalforge_cache") -> None:
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def make_key(self, provider_name: str, prompt_input: Any, context: dict[str, Any]) -> str:
        payload = json.dumps(
            {"provider": provider_name, "input": prompt_input, "context": context},
            sort_keys=True,
            default=str,
        )
        return hashlib.sha256(payload.encode()).hexdigest()

    def _path(self, key: str) -> Path:
        return self.directory / f"{key}.json"

    def get(self, key: str) -> ProviderResponse | None:
        path = self._path(key)
        if not path.exists():
            return None
        return ProviderResponse.model_validate_json(path.read_text(encoding="utf-8"))

    def set(self, key: str, response: ProviderResponse) -> None:
        self._path(key).write_text(response.model_dump_json(), encoding="utf-8")
