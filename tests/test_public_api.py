"""Tests for public API (__init__.py) exports."""

from __future__ import annotations

import pytest

import flask_apcore


# ---------------------------------------------------------------------------
# All exports exist
# ---------------------------------------------------------------------------


class TestExportsExist:
    """All declared exports exist in flask_apcore."""

    EXPECTED_EXPORTS = [
        "Apcore",
        "__version__",
        "module",
        "ACL",
        "ACLRule",
        "ACLAuthorizer",
        "Config",
        "Context",
        "Executor",
        "Identity",
        "ModuleAnnotations",
        "ModuleDescriptor",
        "Registry",
        # Approval system
        "ApprovalHandler",
        "InMemoryApprovalHandler",
        "ApprovalRequest",
        "ApprovalResult",
        # Cancellation
        "CancelToken",
        # Events
        "EventEmitter",
        "EventSubscriber",
        "ApCoreEvent",
        # Preflight
        "PreflightResult",
        # Module types
        "FunctionModule",
        "ModuleExample",
        # Errors
        "ModuleError",
        "ModuleNotFoundError",
        "ACLDeniedError",
        "SchemaValidationError",
        "InvalidInputError",
        # System modules
        "register_sys_modules",
    ]

    @pytest.mark.parametrize("name", EXPECTED_EXPORTS)
    def test_export_exists(self, name):
        assert hasattr(flask_apcore, name), f"Missing export: {name}"

    def test_all_list_complete(self):
        for name in self.EXPECTED_EXPORTS:
            assert name in flask_apcore.__all__, f"{name} not in __all__"

    def test_no_extra_public_exports(self):
        """__all__ should only contain the expected exports."""
        for name in flask_apcore.__all__:
            assert name in self.EXPECTED_EXPORTS, f"Unexpected export: {name}"

    @pytest.mark.parametrize("name", ["Middleware", "AutoApproveHandler", "AlwaysDenyHandler", "ExtensionManager"])
    def test_removed_symbols_not_exported(self, name):
        assert not hasattr(flask_apcore, name)


# ---------------------------------------------------------------------------
# Version
# ---------------------------------------------------------------------------


class TestVersion:
    """__version__ matches expected value."""

    def test_version_is_string(self):
        assert isinstance(flask_apcore.__version__, str)


# ---------------------------------------------------------------------------
# Re-exported types are the actual APCore / Kit classes
# ---------------------------------------------------------------------------


class TestReExportedTypes:
    """Re-exported types are identical to their APCore Kit originals."""

    def test_apcore_class(self):
        from flask_apcore.extension import Apcore as ExtApcore

        assert flask_apcore.Apcore is ExtApcore

    def test_module_decorator(self):
        from apcore_kit.core.decorator import module

        assert flask_apcore.module is module

    def test_registry(self):
        from apcore_kit.core import Registry

        assert flask_apcore.Registry is Registry

    def test_executor(self):
        from apcore_kit.core import Executor

        assert flask_apcore.Executor is Executor

    def test_context(self):
        from apcore_kit.core import Context

        assert flask_apcore.Context is Context

    def test_identity(self):
        from apcore_kit.core import Identity

        assert flask_apcore.Identity is Identity

    def test_acl(self):
        from apcore_kit.config import ACL

        assert flask_apcore.ACL is ACL

    def test_acl_rule(self):
        from apcore_kit.config import ACLRule

        assert flask_apcore.ACLRule is ACLRule

    def test_acl_authorizer(self):
        from apcore_kit.config import ACLAuthorizer

        assert flask_apcore.ACLAuthorizer is ACLAuthorizer

    def test_config(self):
        from apcore_kit.config import Config

        assert flask_apcore.Config is Config

    def test_approval_handler(self):
        from apcore_kit.core import ApprovalHandler

        assert flask_apcore.ApprovalHandler is ApprovalHandler

    def test_in_memory_approval_handler(self):
        from apcore_kit.core import InMemoryApprovalHandler

        assert flask_apcore.InMemoryApprovalHandler is InMemoryApprovalHandler

    def test_events(self):
        from apcore_kit.runtime import ApCoreEvent, EventEmitter, EventSubscriber

        assert flask_apcore.EventEmitter is EventEmitter
        assert flask_apcore.EventSubscriber is EventSubscriber
        assert flask_apcore.ApCoreEvent is ApCoreEvent

    def test_register_sys_modules(self):
        from apcore_kit.ops import register_sys_modules

        assert flask_apcore.register_sys_modules is register_sys_modules

    def test_module_annotations(self):
        from apcore_kit.core import ModuleAnnotations

        assert flask_apcore.ModuleAnnotations is ModuleAnnotations

    def test_module_descriptor(self):
        from apcore_kit.core import ModuleDescriptor

        assert flask_apcore.ModuleDescriptor is ModuleDescriptor
