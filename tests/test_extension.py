"""Tests for flask_apcore.extension – Apcore class with layered init_app."""

from __future__ import annotations

from flask import Flask


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_app(tmp_path, **overrides) -> Flask:
    """Create a minimal Flask app with APCORE_* config overrides."""
    app = Flask(__name__)
    app.config["TESTING"] = True
    app.config["APCORE_MODULE_DIR"] = str(tmp_path / "modules")
    app.config["APCORE_AUTO_DISCOVER"] = False
    for k, v in overrides.items():
        app.config[k] = v
    return app


# ===========================================================================
# Direct init: Apcore(app)
# ===========================================================================


class TestDirectInit:
    """When Apcore is initialized directly with Apcore(app)."""

    def test_apcore_extension_registered(self, tmp_path) -> None:
        from flask_apcore import Apcore

        app = _make_app(tmp_path)
        Apcore(app)
        assert "apcore" in app.extensions

    def test_ext_data_has_expected_keys(self, tmp_path) -> None:
        from flask_apcore import Apcore

        app = _make_app(tmp_path)
        Apcore(app)
        ext_data = app.extensions["apcore"]

        assert "registry" in ext_data
        assert "executor" in ext_data
        assert "settings" in ext_data
        assert "outcome_observers" in ext_data
        assert "metrics_collector" in ext_data
        assert "extension_manager" not in ext_data

    def test_executor_is_none_initially(self, tmp_path) -> None:
        from flask_apcore import Apcore

        app = _make_app(tmp_path)
        Apcore(app)
        assert app.extensions["apcore"]["executor"] is None


# ===========================================================================
# Factory pattern: init_app()
# ===========================================================================


class TestFactoryPattern:
    """When using the factory pattern with init_app()."""

    def test_init_app(self, tmp_path) -> None:
        from flask_apcore import Apcore

        apcore = Apcore()
        app = _make_app(tmp_path)
        apcore.init_app(app)
        assert "apcore" in app.extensions

    def test_multiple_apps(self, tmp_path) -> None:
        from flask_apcore import Apcore

        apcore = Apcore()
        app1 = _make_app(tmp_path)
        app2 = _make_app(tmp_path)
        apcore.init_app(app1)
        apcore.init_app(app2)
        assert "apcore" in app1.extensions
        assert "apcore" in app2.extensions
        # Each app should have its own registry
        assert app1.extensions["apcore"]["registry"] is not app2.extensions["apcore"]["registry"]


# ===========================================================================
# Registry creation
# ===========================================================================


class TestRegistryCreation:
    """Registry is created during init_app and accessible."""

    def test_registry_created(self, tmp_path) -> None:
        from flask_apcore import Apcore
        from apcore_kit.core import Registry

        app = _make_app(tmp_path)
        Apcore(app)
        reg = app.extensions["apcore"]["registry"]
        assert isinstance(reg, Registry)

    def test_get_registry_convenience(self, tmp_path) -> None:
        from flask_apcore import Apcore
        from flask_apcore.registry import get_registry

        app = _make_app(tmp_path)
        Apcore(app)
        with app.app_context():
            reg = get_registry()
        assert reg is app.extensions["apcore"]["registry"]


# ===========================================================================
# ExtensionManager removed in APCore 0.35
# ===========================================================================


class TestExtensionManagerRemoved:
    """ExtensionManager was removed in APCore 0.35 and is not stored."""

    def test_extension_manager_absent(self, tmp_path) -> None:
        from flask_apcore import Apcore

        app = _make_app(tmp_path)
        Apcore(app)
        assert "extension_manager" not in app.extensions["apcore"]
        assert not hasattr(Apcore, "extension_manager")


# ===========================================================================
# CLI commands registered
# ===========================================================================


class TestCLIRegistered:
    """CLI commands are registered during init_app."""

    def test_apcore_command_group_registered(self, tmp_path) -> None:
        from flask_apcore import Apcore

        app = _make_app(tmp_path)
        Apcore(app)
        # Flask's CLI uses click groups; check "apcore" is a registered command
        runner = app.test_cli_runner()
        result = runner.invoke(args=["apcore", "--help"])
        assert result.exit_code == 0
        assert "apcore" in result.output.lower()


# ===========================================================================
# Auto-discover disabled
# ===========================================================================


class TestAutoDiscoverDisabled:
    """When APCORE_AUTO_DISCOVER is False, no modules should be loaded."""

    def test_no_modules_registered(self, tmp_path) -> None:
        from flask_apcore import Apcore

        app = _make_app(tmp_path)
        Apcore(app)
        reg = app.extensions["apcore"]["registry"]
        assert reg.count == 0


# ===========================================================================
# Observability setup
# ===========================================================================


class TestObservabilitySetup:
    """Observability is set up during init_app."""

    def test_observability_observers_empty_by_default(self, tmp_path) -> None:
        from flask_apcore import Apcore

        app = _make_app(tmp_path)
        Apcore(app)
        assert app.extensions["apcore"]["outcome_observers"] == []

    def test_observability_observers_populated_when_enabled(self, tmp_path) -> None:
        from flask_apcore import Apcore

        app = _make_app(
            tmp_path,
            APCORE_TRACING_ENABLED=True,
            APCORE_METRICS_ENABLED=True,
            APCORE_LOGGING_ENABLED=True,
        )
        Apcore(app)
        observers = app.extensions["apcore"]["outcome_observers"]
        # metrics + logging + error_history + usage (tracing is retired)
        assert len(observers) == 4

    def test_metrics_collector_populated_when_enabled(self, tmp_path) -> None:
        from flask_apcore import Apcore

        app = _make_app(tmp_path, APCORE_METRICS_ENABLED=True)
        Apcore(app)
        from apcore_kit.ops import MetricsCollector

        assert isinstance(app.extensions["apcore"]["metrics_collector"], MetricsCollector)


# ===========================================================================
# Convenience methods
# ===========================================================================


class TestConvenienceMethods:
    """Test Apcore.get_registry() and Apcore.get_executor()."""

    def test_get_registry(self, tmp_path) -> None:
        from flask_apcore import Apcore

        app = _make_app(tmp_path)
        apcore_ext = Apcore(app)
        with app.app_context():
            reg = apcore_ext.get_registry()
        assert reg is app.extensions["apcore"]["registry"]

    def test_get_executor(self, tmp_path) -> None:
        from flask_apcore import Apcore
        from apcore_kit.core import Executor

        app = _make_app(tmp_path)
        apcore_ext = Apcore(app)
        with app.app_context():
            executor = apcore_ext.get_executor()
        assert isinstance(executor, Executor)

    def test_get_executor_includes_obs_observers(self, tmp_path) -> None:
        from apcore_kit.core.perception import ErrorHistoryObserver
        from apcore_kit.ops import MetricsObserver, UsageObserver

        from flask_apcore import Apcore

        app = _make_app(
            tmp_path,
            APCORE_TRACING_ENABLED=True,
            APCORE_METRICS_ENABLED=True,
        )
        apcore_ext = Apcore(app)
        with app.app_context():
            executor = apcore_ext.get_executor()
        observers = executor._governed_config.outcome_observers
        assert len(observers) >= 3
        observer_types = {type(obs) for obs in observers}
        assert MetricsObserver in observer_types
        assert ErrorHistoryObserver in observer_types
        assert UsageObserver in observer_types


# ===========================================================================
# Pydantic flattening — rebuild fidelity
# ===========================================================================


class TestFlattenPreservesResources:
    """Re-registering a flattened module must keep its metadata and resources."""

    def test_resources_survive_pydantic_flattening(self, tmp_path) -> None:
        from apcore_kit.core import FunctionModule, ModuleExample
        from pydantic import BaseModel

        from flask_apcore import Apcore

        class Body(BaseModel):
            title: str

        def create_item(body) -> dict:
            return {"title": body.title}

        # Set the annotation to the class object so ``typing.get_type_hints``
        # can resolve it despite the nested definition.
        create_item.__annotations__["body"] = Body

        app = _make_app(tmp_path)
        apcore_ext = Apcore(app)
        registry = app.extensions["apcore"]["registry"]
        registry.register(
            "test.create_item",
            FunctionModule(
                func=create_item,
                module_id="test.create_item",
                annotations={"requires_approval": True},
                metadata={"source": "binding"},
                display={"alias": "create-item"},
                examples=[ModuleExample(title="demo", inputs={"title": "x"})],
                resources={"timeout": 1500},
            ),
        )

        apcore_ext._flatten_registered_modules(registry)

        module = registry.get("test.create_item")
        assert module.resources == {"timeout": 1500}
        assert module.annotations is not None
        assert module.annotations.requires_approval is True
        assert module.metadata == {"source": "binding"}
        assert module.display == {"alias": "create-item"}
        assert module.examples == [ModuleExample(title="demo", inputs={"title": "x"})]


# ===========================================================================
# System modules (apcore_kit.ops.register_sys_modules)
# ===========================================================================


class TestSystemModules:
    """APCore Kit ops system modules register when enabled."""

    def test_sys_modules_registered(self, tmp_path) -> None:
        from flask_apcore import Apcore

        app = _make_app(tmp_path, APCORE_SYS_MODULES_ENABLED=True)
        Apcore(app)
        ext_data = app.extensions["apcore"]
        registry = ext_data["registry"]
        module_ids = registry.module_ids
        assert "system.health.module" in module_ids
        assert "system.manifest.full" in module_ids
        assert len(ext_data["sys_module_ids"]) >= 5

    def test_sys_modules_disabled_by_default(self, tmp_path) -> None:
        from flask_apcore import Apcore

        app = _make_app(tmp_path)
        Apcore(app)
        assert app.extensions["apcore"]["registry"].count == 0

    def test_sys_modules_share_usage_collector_and_authorizer(self, tmp_path) -> None:
        from unittest import mock

        from flask_apcore import Apcore

        acl_path = tmp_path / "acl.yaml"
        acl_path.write_text(
            "default_effect: allow\n"
            "rules:\n"
            "  - description: Allow all\n"
            "    callers: [\"*\"]\n"
            "    targets: [\"*\"]\n"
            "    effect: allow\n"
        )
        app = _make_app(
            tmp_path,
            APCORE_SYS_MODULES_ENABLED=True,
            APCORE_METRICS_ENABLED=True,
            APCORE_ACL_PATH=str(acl_path),
        )
        from apcore_kit.ops import register_sys_modules as real_register

        with mock.patch("apcore_kit.ops.register_sys_modules", wraps=real_register) as spy:
            Apcore(app)
            assert spy.call_args is not None
            kwargs = spy.call_args.kwargs
            ext_data = app.extensions["apcore"]
            assert kwargs["usage_collector"] is ext_data["usage_collector"]
            assert kwargs["authorizer"] is not None

    def test_system_usage_observes_calls(self, tmp_path) -> None:
        from apcore_kit.core.decorator import module

        from flask_apcore import Apcore

        app = _make_app(tmp_path, APCORE_SYS_MODULES_ENABLED=True, APCORE_METRICS_ENABLED=True)
        Apcore(app)
        ext_data = app.extensions["apcore"]
        registry = ext_data["registry"]

        @module(id="test.echo", registry=registry)
        def echo(value: str = "ok") -> dict:
            return {"value": value}

        executor = ext_data["executor"]
        if executor is None:
            from flask_apcore.registry import build_executor

            executor = build_executor(ext_data)
        assert executor.call("test.echo", {"value": "hello"}) == {"value": "hello"}
        summary = executor.call("system.usage.summary", {"period": "24h"})
        assert summary["total_calls"] >= 1
