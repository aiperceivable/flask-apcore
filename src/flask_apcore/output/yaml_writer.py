"""YAML binding file generator.

Writes ScannedModule instances as .binding.yaml files compatible with
apcore_kit.toolkit.BindingLoader. Delegates to the shared toolkit
``YAMLWriter`` and drops the toolkit-only keys (``examples`` and
``suggested_alias``) that the trusted direct-binding loader rejects.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from apcore_kit.toolkit import YAMLWriter as _ToolkitYAMLWriter

if TYPE_CHECKING:
    from apcore_kit.toolkit import ScannedModule

# Keys the toolkit writer emits that apcore's direct BindingLoader rejects.
_DROP_KEYS = ("examples", "suggested_alias")


class YAMLWriter(_ToolkitYAMLWriter):
    """Generates .binding.yaml files from Flask ScannedModule instances."""

    def _build_binding(self, module: ScannedModule) -> dict[str, Any]:
        binding = super()._build_binding(module)
        for entry in binding.get("bindings", []):
            for key in _DROP_KEYS:
                entry.pop(key, None)
        return binding


__all__ = ["YAMLWriter"]
