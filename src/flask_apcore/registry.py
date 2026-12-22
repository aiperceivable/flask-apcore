"""App-scoped Registry, Executor, and ContextFactory wrappers.

Unlike django-apcore's module-level singletons with threading.Lock,
flask-apcore stores state per-app in app.extensions["apcore"].
This follows Flask's multi-app pattern and enables:
- Multiple Flask apps with separate registries (testing, multi-tenant)
- Clean teardown between test cases
- No global mutable state

Adapted to APCore 0.35 / APCore Kit 0.3:
- Executor governance is wired through constructor arguments
  (``ACLAuthorizer`` + explicit audit opt-out for local Flask routes).
- Legacy middleware is retired; ``APCORE_MIDDLEWARES`` dotted paths are
  resolved as Step 11 ``OutcomeObserver`` instances.
- A local ungoverned executor uses ``local_zero_config=True`` and
  ``audit_disabled=True``. When an ACL is configured the executor is governed
  with ``ACLAuthorizer`` and an explicit ``audit_disabled=True`` opt-out
  (Flask hosts can supply their own audit sink via a future extension).
"""

from __future__ import annotations

import importlib
import logging
from typing import TYPE_CHECKING, Any

from flask import current_app

if TYPE_CHECKING:
    from flask import Flask

logger = logging.getLogger("flask_apcore")

_RETIRED_CONFIG_KEYS = ("pipeline", "mcp.pipeline", "middleware", "mcp.middleware")


def get_registry(app: Flask | None = None) -> Any:
    """Return the apcore Registry for the current Flask app.

    The registry is stored in app.extensions["apcore"]["registry"].
    If no app is provided, uses flask.current_app.

    Args:
        app: Flask app instance, or None to use current_app.

    Returns:
        The apcore Registry scoped to this app.

    Raises:
        RuntimeError: If flask-apcore not initialized or outside app context.
    """
    if app is None:
        app = current_app._get_current_object()
    ext_data = app.extensions.get("apcore")
    if ext_data is None:
        raise RuntimeError("flask-apcore not initialized. " "Call Apcore(app) or apcore.init_app(app) first.")
    return ext_data["registry"]


def get_executor(app: Flask | None = None) -> Any:
    """Return the governed apcore Executor for the current Flask app.

    Lazily created on first call. Configured from APCORE_MIDDLEWARES,
    APCORE_ACL_PATH, APCORE_EXECUTOR_CONFIG, and observability settings.

    Step 11 OutcomeObservers from APCORE_MIDDLEWARES are applied first,
    followed by observability observers (metrics, logging, error history, usage).

    Args:
        app: Flask app instance, or None to use current_app.

    Returns:
        The apcore Executor scoped to this app.

    Raises:
        RuntimeError: If flask-apcore not initialized or outside app context.
    """
    if app is None:
        app = current_app._get_current_object()
    ext_data = app.extensions.get("apcore")
    if ext_data is None:
        raise RuntimeError("flask-apcore not initialized. " "Call Apcore(app) or apcore.init_app(app) first.")

    if ext_data["executor"] is None:
        ext_data["executor"] = build_executor(ext_data)
    return ext_data["executor"]


def build_executor(ext_data: dict[str, Any]) -> Any:
    """Build a governed APCore 0.35 Executor from app extension data.

    Args:
        ext_data: The app.extensions["apcore"] mapping containing registry,
            settings, and resolved outcome_observers.

    Returns:
        A configured Core Executor instance.
    """
    registry = ext_data["registry"]
    settings = ext_data["settings"]

    user_observers = resolve_user_observers(settings)
    obs_observers = list(ext_data.get("outcome_observers", []))
    all_observers = user_observers + obs_observers

    acl = _resolve_acl(settings.acl_path)
    authorizer = None
    local_zero_config = True
    if acl is not None:
        from apcore_kit.config import ACLAuthorizer

        authorizer = ACLAuthorizer(acl)
        local_zero_config = False

    executor_settings = resolve_executor_settings(settings.executor_config)

    from apcore_kit.core import Executor

    kwargs: dict[str, Any] = {
        "authorizer": authorizer,
        "local_zero_config": local_zero_config,
        "audit_disabled": True,
        "outcome_observers": all_observers,
    }
    if executor_settings is not None:
        kwargs["settings"] = executor_settings

    executor = Executor(registry, **kwargs)
    logger.debug(
        "Created apcore.Executor (governed=%s) with %d outcome observers (%d user + %d observability)",
        authorizer is not None,
        len(all_observers),
        len(user_observers),
        len(obs_observers),
    )
    return executor


def resolve_user_observers(settings: Any) -> list[Any]:
    """Instantiate user-configured Step 11 OutcomeObservers from settings."""
    return _resolve_observers(settings.middlewares)


def get_context_factory(app: Flask | None = None) -> Any:
    """Return the ContextFactory for the current Flask app.

    Resolves from APCORE_CONTEXT_FACTORY setting if configured,
    otherwise returns the built-in FlaskContextFactory.

    Args:
        app: Flask app instance, or None to use current_app.

    Returns:
        A ContextFactory instance.

    Raises:
        RuntimeError: If flask-apcore not initialized or outside app context.
    """
    if app is None:
        app = current_app._get_current_object()
    ext_data = app.extensions.get("apcore")
    if ext_data is None:
        raise RuntimeError("flask-apcore not initialized. " "Call Apcore(app) or apcore.init_app(app) first.")

    settings = ext_data["settings"]
    if settings.context_factory is not None:
        module_path, class_name = settings.context_factory.rsplit(".", 1)
        mod = importlib.import_module(module_path)
        cls = getattr(mod, class_name)
        return cls()

    from flask_apcore.context import FlaskContextFactory

    return FlaskContextFactory()


# --- Private helpers --------------------------------------------------------


def _resolve_observers(paths: list[str]) -> list[Any]:
    """Import and instantiate Step 11 OutcomeObserver instances from dotted paths.

    Legacy APCore Middleware classes were removed in 0.35. Each configured path
    must point to a class whose instances expose ``observe(redacted_outcome)``.

    Args:
        paths: List of dotted path strings
            (e.g., 'myapp.observers.AuditObserver').

    Returns:
        List of instantiated observer objects.
    """
    observers = []
    for path in paths:
        if "." not in path:
            raise ValueError(
                f"APCORE_MIDDLEWARES entry {path!r} must be a dotted path to an OutcomeObserver class."
            )
        module_path, class_name = path.rsplit(".", 1)
        mod = importlib.import_module(module_path)
        cls = getattr(mod, class_name)
        observer = cls()
        if not callable(getattr(observer, "observe", None)):
            raise ValueError(
                f"APCORE_MIDDLEWARES entry {path!r} is not a Step 11 OutcomeObserver. "
                "Legacy Middleware was removed in APCore 0.35; provide a class implementing "
                "observe(redacted_outcome)."
            )
        observers.append(observer)
    return observers


def _resolve_acl(path: str | None) -> Any:
    """Load an ACL from a YAML file path.

    Args:
        path: File path to ACL YAML, or None.

    Returns:
        ACL instance or None.
    """
    if path is None:
        return None
    from apcore_kit.config import ACL

    return ACL.load(path)


def resolve_authorizer(settings: Any) -> Any:
    """Build the official ACLAuthorizer from ``settings.acl_path``, if configured."""
    acl = _resolve_acl(getattr(settings, "acl_path", None))
    if acl is None:
        return None
    from apcore_kit.config import ACLAuthorizer

    return ACLAuthorizer(acl)


def _contains_key(data: dict[str, Any], dotted: str) -> bool:
    """Return True if *dotted* is declared either nested or as a literal key."""
    if dotted in data:
        return True
    current: Any = data
    for segment in dotted.split("."):
        if not isinstance(current, dict) or segment not in current:
            return False
        current = current[segment]
    return True


def resolve_executor_settings(data: dict[str, Any] | None) -> Any:
    """Compile APCORE_EXECUTOR_CONFIG into Core ExecutorSettings.

    Args:
        data: Config dict, or None.

    Returns:
        ExecutorSettings instance or None.
    """
    if data is None:
        return None
    for retired in _RETIRED_CONFIG_KEYS:
        if _contains_key(data, retired):
            from apcore_kit.core import InvalidInputError

            raise InvalidInputError(
                code="CONFIG_INVALID",
                message=(
                    f"Retired configuration key '{retired}' is not supported in APCore 0.35. "
                    "Use typed execution extensions instead."
                ),
            )
    from apcore_kit.config import Config, compile_executor_settings

    return compile_executor_settings(Config(data=data))
