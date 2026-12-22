"""Tests for flask_apcore.observability – setup_observability().

APCore 0.35 replaced the middleware chain with Step 11 OutcomeObservers.
Tracing middleware/exporters were retired with no replacement.
"""

from __future__ import annotations

from flask import Flask

from flask_apcore.config import load_settings


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_app(**overrides) -> Flask:
    """Create a Flask app with given APCORE_* config overrides."""
    app = Flask(__name__)
    app.config["TESTING"] = True
    app.config["APCORE_AUTO_DISCOVER"] = False
    for k, v in overrides.items():
        app.config[k] = v
    return app


def _setup(app: Flask) -> dict:
    """Load settings and run setup_observability, returning ext_data."""
    from flask_apcore.observability import setup_observability

    settings = load_settings(app)
    ext_data: dict = {}
    setup_observability(settings, ext_data)
    return ext_data


# ===========================================================================
# Nothing enabled
# ===========================================================================


class TestNothingEnabled:
    """When tracing, metrics, and logging are all disabled."""

    def test_empty_observer_list(self) -> None:
        app = _make_app()
        ext_data = _setup(app)
        assert ext_data["outcome_observers"] == []

    def test_no_metrics_collector(self) -> None:
        app = _make_app()
        ext_data = _setup(app)
        assert ext_data.get("metrics_collector") is None


# ===========================================================================
# Tracing enabled (retired in APCore 0.35)
# ===========================================================================


class TestTracingEnabled:
    """APCORE_TRACING_ENABLED is accepted but in-tree tracing is retired."""

    def test_tracing_retired_logs_warning_and_only_error_history(self, caplog) -> None:
        from apcore_kit.core.perception import ErrorHistoryObserver

        app = _make_app(APCORE_TRACING_ENABLED=True)
        with caplog.at_level("WARNING", logger="flask_apcore"):
            ext_data = _setup(app)
        observers = ext_data["outcome_observers"]
        # Error history is still enabled for any observability setting.
        assert len(observers) == 1
        assert isinstance(observers[0], ErrorHistoryObserver)
        assert "APCORE_TRACING_ENABLED" in caplog.text

    def test_tracing_exporter_settings_do_not_fail(self) -> None:
        for exporter in ("stdout", "memory", "otlp"):
            app = _make_app(
                APCORE_TRACING_ENABLED=True,
                APCORE_TRACING_EXPORTER=exporter,
            )
            ext_data = _setup(app)
            assert len(ext_data["outcome_observers"]) == 1

    def test_error_history_instance_stored(self) -> None:
        from apcore_kit.core.perception import ErrorHistory

        app = _make_app(APCORE_TRACING_ENABLED=True)
        ext_data = _setup(app)
        assert isinstance(ext_data["error_history"], ErrorHistory)


# ===========================================================================
# Metrics enabled
# ===========================================================================


class TestMetricsEnabled:
    """When APCORE_METRICS_ENABLED is True."""

    def test_metrics_observer_created(self) -> None:
        from apcore_kit.core.perception import ErrorHistoryObserver
        from apcore_kit.ops import MetricsObserver, UsageObserver

        app = _make_app(APCORE_METRICS_ENABLED=True)
        ext_data = _setup(app)
        observers = ext_data["outcome_observers"]
        # metrics + error_history + usage
        assert len(observers) == 3
        assert isinstance(observers[0], MetricsObserver)
        assert isinstance(observers[1], ErrorHistoryObserver)
        assert isinstance(observers[2], UsageObserver)

    def test_metrics_collector_stored(self) -> None:
        app = _make_app(APCORE_METRICS_ENABLED=True)
        ext_data = _setup(app)
        from apcore_kit.ops import MetricsCollector

        assert isinstance(ext_data["metrics_collector"], MetricsCollector)

    def test_usage_collector_stored(self) -> None:
        app = _make_app(APCORE_METRICS_ENABLED=True)
        ext_data = _setup(app)
        from apcore_kit.ops import UsageCollector

        assert isinstance(ext_data["usage_collector"], UsageCollector)

    def test_custom_buckets(self) -> None:
        buckets = [0.01, 0.05, 0.1, 0.5, 1.0]
        app = _make_app(
            APCORE_METRICS_ENABLED=True,
            APCORE_METRICS_BUCKETS=buckets,
        )
        ext_data = _setup(app)
        collector = ext_data["metrics_collector"]
        assert collector._buckets == tuple(sorted(buckets))


# ===========================================================================
# Logging enabled
# ===========================================================================


class TestLoggingEnabled:
    """When APCORE_LOGGING_ENABLED is True."""

    def test_logging_observer_created(self) -> None:
        from apcore_kit.core.perception import ErrorHistoryObserver
        from apcore_kit.ops import LoggingObserver

        app = _make_app(APCORE_LOGGING_ENABLED=True)
        ext_data = _setup(app)
        observers = ext_data["outcome_observers"]
        # logging + error_history
        assert len(observers) == 2
        assert isinstance(observers[0], LoggingObserver)
        assert isinstance(observers[1], ErrorHistoryObserver)


# ===========================================================================
# All enabled
# ===========================================================================


class TestAllEnabled:
    """When tracing, metrics, and logging are all enabled."""

    def test_all_observers(self) -> None:
        app = _make_app(
            APCORE_TRACING_ENABLED=True,
            APCORE_METRICS_ENABLED=True,
            APCORE_LOGGING_ENABLED=True,
        )
        ext_data = _setup(app)
        observers = ext_data["outcome_observers"]
        # metrics + logging + error_history + usage (tracing is retired)
        assert len(observers) == 4

    def test_correct_types(self) -> None:
        from apcore_kit.core.perception import ErrorHistoryObserver
        from apcore_kit.ops import LoggingObserver, MetricsObserver, UsageObserver

        app = _make_app(
            APCORE_TRACING_ENABLED=True,
            APCORE_METRICS_ENABLED=True,
            APCORE_LOGGING_ENABLED=True,
        )
        ext_data = _setup(app)
        observers = ext_data["outcome_observers"]

        types = {type(obs) for obs in observers}
        assert MetricsObserver in types
        assert LoggingObserver in types
        assert ErrorHistoryObserver in types
        assert UsageObserver in types

    def test_metrics_collector_present(self) -> None:
        app = _make_app(
            APCORE_TRACING_ENABLED=True,
            APCORE_METRICS_ENABLED=True,
            APCORE_LOGGING_ENABLED=True,
        )
        ext_data = _setup(app)
        assert ext_data["metrics_collector"] is not None


# ===========================================================================
# Threshold alerts (PlatformNotify replacement)
# ===========================================================================


class TestThresholdAlerts:
    """ThresholdAlertObserver replaces PlatformNotifyMiddleware."""

    def test_threshold_observer_created_with_events_and_metrics(self) -> None:
        from apcore_kit.core.perception import ThresholdAlertObserver
        from apcore_kit.runtime import EventEmitter

        app = _make_app(
            APCORE_METRICS_ENABLED=True,
            APCORE_SYS_MODULES_EVENTS_ENABLED=True,
        )
        ext_data = _setup(app)
        assert isinstance(ext_data["event_emitter"], EventEmitter)
        observers = ext_data["outcome_observers"]
        assert any(isinstance(obs, ThresholdAlertObserver) for obs in observers)

    def test_no_threshold_observer_without_metrics(self) -> None:
        from apcore_kit.core.perception import ThresholdAlertObserver

        app = _make_app(APCORE_SYS_MODULES_EVENTS_ENABLED=True)
        ext_data = _setup(app)
        observers = ext_data["outcome_observers"]
        assert not any(isinstance(obs, ThresholdAlertObserver) for obs in observers)
