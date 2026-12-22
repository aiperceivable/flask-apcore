"""Tests for flask_apcore.registry – get_registry, get_executor, get_context_factory."""

from __future__ import annotations

import pytest
from flask import Flask

from flask_apcore.config import load_settings


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_app(**overrides) -> Flask:
    """Create a minimal Flask app with APCORE_* config overrides."""
    app = Flask(__name__)
    app.config["TESTING"] = True
    app.config["APCORE_AUTO_DISCOVER"] = False
    for k, v in overrides.items():
        app.config[k] = v
    return app


class _DummyObserver:
    """Step 11 OutcomeObserver used to test APCORE_MIDDLEWARES resolution."""

    def __init__(self) -> None:
        self.observed: list = []

    def observe(self, redacted_outcome) -> None:
        self.observed.append(redacted_outcome)


class _LegacyMiddleware:
    """A class shaped like a removed APCore 0.34 Middleware."""

    def before(self, module_id, inputs, context):
        return None


def _init_ext_data(app: Flask, **extra) -> dict:
    """Manually set up app.extensions['apcore'] for unit testing registry functions."""
    from apcore_kit.core import Registry

    settings = load_settings(app)
    registry = Registry()
    ext_data = {
        "registry": registry,
        "executor": None,
        "settings": settings,
        "outcome_observers": [],
        "metrics_collector": None,
    }
    ext_data.update(extra)
    app.extensions["apcore"] = ext_data
    return ext_data


# ===========================================================================
# get_registry()
# ===========================================================================


class TestGetRegistry:
    """Tests for get_registry()."""

    def test_returns_registry(self) -> None:
        from flask_apcore.registry import get_registry

        app = _make_app()
        ext_data = _init_ext_data(app)
        with app.app_context():
            reg = get_registry()
        assert reg is ext_data["registry"]

    def test_with_explicit_app(self) -> None:
        from flask_apcore.registry import get_registry

        app = _make_app()
        ext_data = _init_ext_data(app)
        reg = get_registry(app)
        assert reg is ext_data["registry"]

    def test_raises_when_not_initialized(self) -> None:
        from flask_apcore.registry import get_registry

        app = _make_app()
        with app.app_context():
            with pytest.raises(RuntimeError, match="flask-apcore not initialized"):
                get_registry()


# ===========================================================================
# get_executor()
# ===========================================================================


class TestGetExecutor:
    """Tests for get_executor()."""

    def test_creates_executor_lazily(self) -> None:
        from flask_apcore.registry import get_executor

        app = _make_app()
        _init_ext_data(app)
        with app.app_context():
            executor = get_executor()
        from apcore_kit.core import Executor

        assert isinstance(executor, Executor)
        assert executor.governance_state().acl_configured is False

    def test_caches_on_second_call(self) -> None:
        from flask_apcore.registry import get_executor

        app = _make_app()
        _init_ext_data(app)
        with app.app_context():
            executor1 = get_executor()
            executor2 = get_executor()
        assert executor1 is executor2

    def test_combines_user_and_obs_observers(self) -> None:
        """Executor includes user OutcomeObservers followed by observability observers."""
        from flask_apcore.registry import get_executor

        app = _make_app(
            APCORE_TRACING_ENABLED=True,
            APCORE_METRICS_ENABLED=True,
            APCORE_MIDDLEWARES=["tests.test_registry._DummyObserver"],
        )
        settings = load_settings(app)

        from flask_apcore.observability import setup_observability

        ext_data_partial: dict = {}
        setup_observability(settings, ext_data_partial)

        from apcore_kit.core import Registry

        registry = Registry()
        ext_data = {
            "registry": registry,
            "executor": None,
            "settings": settings,
            **ext_data_partial,
        }
        app.extensions["apcore"] = ext_data

        with app.app_context():
            executor = get_executor()
            observers = executor._governed_config.outcome_observers
            assert isinstance(observers[0], _DummyObserver)
            # user observer + metrics + error_history + usage
            assert len(observers) == 4

    def test_legacy_middleware_path_is_rejected(self) -> None:
        """Legacy Middleware classes are rejected with a clear error."""
        from flask_apcore.registry import get_executor

        app = _make_app(APCORE_MIDDLEWARES=["tests.test_registry._LegacyMiddleware"])
        _init_ext_data(app)
        with app.app_context():
            with pytest.raises(ValueError, match="not a Step 11 OutcomeObserver"):
                get_executor()

    def test_acl_authorizer_wired(self, tmp_path) -> None:
        """APCORE_ACL_PATH builds a governed Executor with ACLAuthorizer."""
        from flask_apcore.registry import get_executor

        acl_file = tmp_path / "acl.yaml"
        acl_file.write_text("default_effect: deny\nrules: []\n")
        app = _make_app(APCORE_ACL_PATH=str(acl_file))
        _init_ext_data(app)
        with app.app_context():
            executor = get_executor()
            assert executor.governance_state().acl_configured is True

    def test_executor_config_compiled_to_settings(self) -> None:
        """APCORE_EXECUTOR_CONFIG is compiled into Core ExecutorSettings."""
        from flask_apcore.registry import get_executor

        app = _make_app(APCORE_EXECUTOR_CONFIG={"executor": {"default_timeout": 1234}})
        _init_ext_data(app)
        with app.app_context():
            executor = get_executor()
            assert executor._settings.default_timeout_ms == 1234

    def test_retired_executor_config_keys_rejected(self) -> None:
        """Retired pipeline/middleware keys fail with CONFIG_INVALID."""
        from flask_apcore.registry import get_executor

        app = _make_app(APCORE_EXECUTOR_CONFIG={"middleware": []})
        _init_ext_data(app)
        with app.app_context():
            with pytest.raises(Exception, match="CONFIG_INVALID|Retired configuration key"):
                get_executor()

    def test_raises_when_not_initialized(self) -> None:
        from flask_apcore.registry import get_executor

        app = _make_app()
        with app.app_context():
            with pytest.raises(RuntimeError, match="flask-apcore not initialized"):
                get_executor()


# ===========================================================================
# get_context_factory()
# ===========================================================================


class TestGetContextFactory:
    """Tests for get_context_factory()."""

    def test_returns_flask_context_factory_by_default(self) -> None:
        from flask_apcore.registry import get_context_factory
        from flask_apcore.context import FlaskContextFactory

        app = _make_app()
        _init_ext_data(app)
        with app.app_context():
            factory = get_context_factory()
        assert isinstance(factory, FlaskContextFactory)

    def test_resolves_custom_dotted_path(self) -> None:
        from flask_apcore.registry import get_context_factory

        app = _make_app(
            APCORE_CONTEXT_FACTORY="flask_apcore.context.FlaskContextFactory",
        )
        _init_ext_data(app)
        with app.app_context():
            factory = get_context_factory()
        from flask_apcore.context import FlaskContextFactory

        assert isinstance(factory, FlaskContextFactory)

    def test_raises_when_not_initialized(self) -> None:
        from flask_apcore.registry import get_context_factory

        app = _make_app()
        with app.app_context():
            with pytest.raises(RuntimeError, match="flask-apcore not initialized"):
                get_context_factory()
