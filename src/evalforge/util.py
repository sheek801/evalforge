"""Small shared helpers: dynamic loading of user code referenced from YAML config."""

from __future__ import annotations

import importlib
from typing import Any


def load_callable_or_instance(target: str) -> Any:
    """Resolve a ``"module.submodule:attr"`` string to the object it names.

    Used for `type: custom` providers/scorers so a suite config can point at
    arbitrary user code without EvalForge needing to know about it in advance.
    """
    if ":" not in target:
        raise ValueError(
            f"Invalid target '{target}'. Expected 'module.path:attribute', e.g. 'myapp.evals:my_provider'."
        )
    module_name, attr_name = target.split(":", 1)
    module = importlib.import_module(module_name)
    obj = module
    for part in attr_name.split("."):
        obj = getattr(obj, part)
    return obj() if isinstance(obj, type) else obj
