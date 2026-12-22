"""Python @module code generator.

Thin subclass of ``apcore_kit.toolkit.PythonWriter`` that rewrites the
generated imports to the unified SDK namespace and imports
``ModuleAnnotations`` (the shared toolkit template emits
``ModuleAnnotations(...)`` annotations without importing the symbol).
"""

from __future__ import annotations

import re
from typing import Any

from apcore_kit.toolkit import PythonWriter as _ToolkitPythonWriter

_IMPORT_RE = re.compile(r"^from apcore(?:\.decorator)? import module$", re.MULTILINE)


class PythonWriter(_ToolkitPythonWriter):
    """Generates runnable Python files with ``@module``-decorated functions."""

    def _generate_code(self, module: Any, timestamp: str) -> str:
        code = super()._generate_code(module, timestamp)
        replacement = (
            "from apcore_kit.core import ModuleAnnotations\n"
            "from apcore_kit.core.decorator import module"
        )
        return _IMPORT_RE.sub(replacement, code, count=1)


__all__ = ["PythonWriter"]
