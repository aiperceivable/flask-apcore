"""Observability auto-setup for flask-apcore.

Reads ApcoreSettings and creates APCore 0.35 Step 11 ``OutcomeObserver``
instances plus their collectors. Called during ``Apcore.init_app()`` to
populate the ext_data dict with observers that are passed to the governed
``Executor``.

APCore 0.35 retired the legacy middleware chain, including
``TracingMiddleware`` and all tracing exporters. Metrics, structured logging,
error history, usage tracking, and threshold alerts now use read-only
``OutcomeObserver`` implementations from ``apcore_kit.ops`` and
``apcore_kit.core.perception``.
"""

from __future__ import annotations

import logging
import sys
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from flask_apcore.config import ApcoreSettings

logger = logging.getLogger("flask_apcore")


def _alert_to_event(alert: Any) -> Any:
    """Convert a Core ``AlertEvent`` into a runtime ``ApCoreEvent``."""
    from apcore_kit.runtime import ApCoreEvent

    if alert.metric == "error_rate":
        event_type = "apcore.health.error_threshold_exceeded"
        severity = "error"
        data = {"error_rate": alert.value, "threshold": alert.threshold}
    else:
        event_type = "apcore.health.latency_threshold_exceeded"
        severity = "warn"
        data = {"avg_latency_ms": alert.value, "threshold": alert.threshold}
    return ApCoreEvent(
        event_type=event_type,
        module_id=alert.module_id,
        timestamp=datetime.now(timezone.utc).isoformat(),
        severity=severity,
        data=data,
    )


def setup_observability(settings: ApcoreSettings, ext_data: dict[str, Any]) -> None:
    """Configure Step 11 outcome observers from settings.

    Inspects ``settings.tracing_enabled``, ``settings.metrics_enabled``, and
    ``settings.logging_enabled`` to create the appropriate ``OutcomeObserver``
    instances.

    Results are stored in *ext_data*:
    - ``ext_data["outcome_observers"]``: list of Step 11 observer instances
    - ``ext_data["metrics_collector"]``: MetricsCollector instance (or None)
    - ``ext_data["usage_collector"]``: ops UsageCollector (or None)
    - ``ext_data["error_history"]``: Core perception ErrorHistory (or None)
    - ``ext_data["event_emitter"]``: runtime EventEmitter (or None)

    Args:
        settings: Validated ApcoreSettings from load_settings().
        ext_data: Mutable dict that will be stored in app.extensions["apcore"].
    """
    observers: list[Any] = []
    metrics_collector = None
    usage_collector = None
    usage_observer = None
    error_history = None

    # --- Tracing ---
    # APCore 0.35 retired the in-tree tracing middleware and exporters. Hosts
    # should use a standard OpenTelemetry SDK/tracer instead.
    if settings.tracing_enabled:
        logger.warning(
            "APCORE_TRACING_ENABLED is ignored: in-tree tracing middleware and "
            "exporters were retired in APCore 0.35. Configure OpenTelemetry in "
            "the host application to export spans."
        )

    # --- Metrics ---
    if settings.metrics_enabled:
        from apcore_kit.ops import MetricsCollector, MetricsObserver, UsageCollector, UsageObserver

        if settings.metrics_buckets is not None:
            metrics_collector = MetricsCollector(buckets=tuple(settings.metrics_buckets))
        else:
            metrics_collector = MetricsCollector()

        observers.append(MetricsObserver(metrics_collector))

        registry = ext_data.get("registry")
        if registry is not None and hasattr(metrics_collector, "attach_registry"):
            ext_data["metrics_detach_registry"] = metrics_collector.attach_registry(registry)

        usage_collector = UsageCollector()
        usage_observer = UsageObserver(usage_collector)
        ext_data["usage_collector"] = usage_collector
        logger.debug("Observability: metrics enabled")

    # --- Logging ---
    if settings.logging_enabled:
        from apcore_kit.ops import ContextLogger, LoggingObserver

        obs_logger = ContextLogger(
            name="apcore.obs_logging",
            output_format=settings.logging_format,
            level=settings.logging_level.lower(),
            output=sys.stderr,
        )
        observers.append(LoggingObserver(logger=obs_logger))
        logger.debug(
            "Observability: logging enabled (format=%s, level=%s)",
            settings.logging_format,
            settings.logging_level,
        )

    # --- Error History ---
    if settings.tracing_enabled or settings.metrics_enabled or settings.logging_enabled:
        from apcore_kit.core.perception import ErrorHistory, ErrorHistoryObserver

        error_history = ErrorHistory()
        observers.append(ErrorHistoryObserver(error_history))
        ext_data["error_history"] = error_history
        logger.debug("Observability: error history enabled")

    # --- Usage Tracking ---
    if usage_observer is not None:
        observers.append(usage_observer)
        logger.debug("Observability: usage tracking enabled")

    # --- Platform Notify (threshold alerts) ---
    if settings.sys_modules_events_enabled and metrics_collector is not None:
        from apcore_kit.core.perception import (
            ThresholdAlertObserver,
            UsageCollector as PerceptionUsageCollector,
            UsageObserver as PerceptionUsageObserver,
        )
        from apcore_kit.runtime import EventEmitter

        event_emitter = ext_data.get("event_emitter")
        if event_emitter is None:
            event_emitter = EventEmitter()
            ext_data["event_emitter"] = event_emitter

        # ThresholdAlertObserver reads Core's bounded perception collector,
        # which is distinct from the ops UsageCollector backing system.usage.*.
        perception_collector = PerceptionUsageCollector()
        observers.append(PerceptionUsageObserver(perception_collector))

        def _on_alert(alert: Any, emitter: Any = event_emitter) -> None:
            emitter.emit(_alert_to_event(alert))

        observers.append(
            ThresholdAlertObserver(
                on_alert=_on_alert,
                collector=perception_collector,
                error_rate_threshold=0.1,
                latency_threshold_ms=5000.0,
            )
        )
        logger.debug("Observability: threshold alerts enabled")

    ext_data["outcome_observers"] = observers
    ext_data["metrics_collector"] = metrics_collector
