# Changelog

All notable changes to this project will be documented in this file.

## [0.5.0] - 2026-12-21

Migration to the unified **APCore 0.35.0 + APCore Kit 0.3.0** SDK
(`apcore-kit`; published PyPI `apcore-kit` 0.3.1). This is a breaking release
for integrations that imported removed APCore 0.33/0.34 APIs.

### Changed

- **Dependencies**: replaced the split `apcore`, `apcore-toolkit`,
  `apcore-mcp`, and `apcore-cli` packages with
  `apcore-kit[toolkit] >= 0.3.0`; optional extras are now
  `mcp = ["apcore-kit[mcp]>=0.3.0"]` and
  `cli = ["apcore-kit[cli]>=0.3.0"]`.
- **Third-party floors raised to current releases**: `flask >= 3.1.3`,
  `pydantic >= 2.14.4`, `PyYAML >= 6.0.5`, `flask-smorest >= 0.47.0`,
  `flask-restx >= 1.3.2`; dev tools raised to current releases (`pytest >= 9.2.0`,
  `pytest-flask >= 1.3.0`, `pytest-asyncio >= 1.5.0`, `ruff >= 0.17.8`,
  `mypy >= 2.5.0`, `pre-commit >= 4.7.0`, `coverage >= 7.18.0`,
  `apdev[dev] >= 0.2.11`).
- **Imports migrated** to the unified namespace: `apcore` -> `apcore_kit.core`,
  `apcore.config` / `ACL` / `Config` -> `apcore_kit.config`,
  `apcore_toolkit` -> `apcore_kit.toolkit`, `apcore_mcp` -> `apcore_kit.mcp`,
  events -> `apcore_kit.runtime`, system modules ->
  `apcore_kit.ops.register_sys_modules`, and perception observers ->
  `apcore_kit.core.perception`.
- **Executor governance** is now wired at construction:
  - `APCORE_ACL_PATH` loads a Kit ACL and supplies `ACLAuthorizer` to
    `Executor(...)` with an explicit `audit_disabled=True` opt-out.
  - Executors without an ACL are assembled as local ungoverned executors with
    `local_zero_config=True` and `audit_disabled=True`.
  - `APCORE_EXECUTOR_CONFIG` is compiled into Core `ExecutorSettings` via
    `compile_executor_settings`. Declared retired `middleware`, `mcp.middleware`,
    `pipeline`, or `mcp.pipeline` keys fail with `CONFIG_INVALID`.
- **Observability** now uses Step 11 `OutcomeObserver`s:
  - `MetricsMiddleware` -> `apcore_kit.ops.MetricsObserver`
  - `ObsLoggingMiddleware` -> `apcore_kit.ops.LoggingObserver` with
    `apcore_kit.ops.ContextLogger`
  - `ErrorHistoryMiddleware` -> `apcore_kit.core.perception.ErrorHistoryObserver`
  - `UsageMiddleware` -> `apcore_kit.ops.UsageObserver` (with the
    `apcore_kit.ops.UsageCollector` shared with `system.usage.*` modules)
  - `PlatformNotifyMiddleware` -> `apcore_kit.core.perception.ThresholdAlertObserver`
    emitting `ApCoreEvent`s on the runtime `EventEmitter`
  - `APCORE_MIDDLEWARES` dotted paths are resolved as Step 11 observers instead
    of legacy middleware; non-observer classes are rejected with a clear error.
- **Approval modes** now resolve to `apcore_kit.core.InMemoryApprovalHandler`
  (`auto-approve` -> `default_decision="approved"`, `always-deny` ->
  `default_decision="rejected"`); `elicit` remains
  `apcore_kit.mcp.ElicitationApprovalHandler`.
- **Output formatter resolution** uses `apcore_kit.toolkit.resolve_formatter_target`,
  translating legacy `apcore_toolkit.*` formatter paths to
  `apcore_kit.toolkit.*`.
- **YAML bindings** delegate to the shared `apcore_kit.toolkit.YAMLWriter`.
- **HTTP/SSE MCP serving** with ACL + JWT now compiles a remote-governance-ready
  `BoundEntry` with an in-memory fail-closed audit sink, matching APCore 0.35's
  mandatory remote governance contract.

### Removed

- Re-exports of deleted Core symbols: `Middleware`, `AutoApproveHandler`,
  `AlwaysDenyHandler`. New equivalents exported: `ACLRule`, `ACLAuthorizer`,
  `InMemoryApprovalHandler`, `ApprovalRequest`, `ApprovalResult`.
- The `Apcore.extension_manager` property and
  `app.extensions["apcore"]["extension_manager"]` entry (`ExtensionManager`
  removed from Core 0.35).
- `app.extensions["apcore"]["observability_middlewares"]` in favour of
  `app.extensions["apcore"]["outcome_observers"]`.
- In-tree tracing middleware/exporters (`APCORE_TRACING_*` settings remain
  accepted for compatibility but log a warning and do not wire tracing; use a
  standard OpenTelemetry SDK).

### Notes

- `APCORE_MIDDLEWARES` keeps its configuration key name for compatibility, but
  its values must now be dotted paths to `OutcomeObserver` classes implementing
  `observe(redacted_outcome)`.
- `APCORE_SYS_MODULES_EVENTS_ENABLED` now controls the runtime `EventEmitter`
  and threshold-alert observer; `register_sys_modules` registers system modules
  from `apcore_kit.ops`.

### Fixed

- YAML binding output now omits the toolkit-only `examples` and `suggested_alias` keys rejected by `BindingLoader`, so `flask apcore scan --output yaml` files load on startup (while preserving `display`).
- System modules now share the `apcore_kit.ops` usage collector and receive the configured `ACLAuthorizer`, so `system.usage.*` counts real calls and `system.manifest.*` respects ACL visibility. Threshold alerts use a separate Core perception collector as required by `ThresholdAlertObserver`.


## [0.4.2] - 2026-11-23

Dependency uplift to the aligned apcore 0.33.0 / apcore-toolkit 0.15.0 /
apcore-mcp 0.23.4 release train. All 505 tests pass.

### Changed

- **Dependency floors raised**: `apcore >= 0.33.0` (was `>= 0.32.2`),
  `apcore-toolkit >= 0.15.0` (was `>= 0.14.1`), and `apcore-mcp >= 0.23.4`
  (was `>= 0.23.3`). The README requirements list, the JWT/approval
  installation hints, and their tests now name the same versions.
- **`Apcore` Pydantic flattening preserves `resources`.** apcore 0.33.0 added a
  first-class `resources` block (including the per-module `timeout` budget).
  When auto-discovery re-registers a module whose function takes Pydantic model
  parameters, the rebuilt `FunctionModule` now forwards `resources`; previously
  the declared budget was silently dropped and execution fell back to
  `executor.default_timeout`. It also preserves `display` and `examples`
  alongside the documentation, annotations and metadata it already kept.

### Notes

- No other code change was required. The toolkit 0.15.0 effective-parameter
  scanning and proxy preflight are opt-in surfaces used by apcore-mcp's and
  apcore-cli's standalone OpenAPI backends; Flask's native url-map scanner and
  the CLI/extension surfaces this package calls are unchanged.

## [0.4.1] - 2026-11-03

Dependency uplift to the aligned apcore 0.32.2 / apcore-toolkit 0.14.1 / apcore-mcp 0.23.3 release train. All tests pass.

### Changed

- **Dependency floors raised**: `apcore >= 0.32.2` (was `>= 0.26.0`), `apcore-toolkit >= 0.14.1` (was `>= 0.10.0`), `apcore-mcp >= 0.23.3` (was `>= 0.17.2`).
- **YAML bindings now declare `spec_version: "1.0"`** at the document root, matching `apcore-toolkit`'s `YAMLWriter` and satisfying apcore's `BindingLoader`, which warns when the key is absent.
- Missing-`apcore-mcp` error messages and README now name the current floor (`>= 0.23.3`) instead of the original feature floor.
- **Ruff rule selection pinned to `["E4", "E7", "E9", "F"]`** in `pyproject.toml`. Ruff 0.16 widened its implicit default set (SIM/UP/RUF/BLE/TRY/...), so an unpinned CI `pip install` failed while an older local ruff passed. Matches the convention already used by `apcore-python` and `apcore-toolkit-python`.

### Fixed

- **`BaseScanner.infer_annotations_from_method` docstring** now documents that `HEAD` and `OPTIONS` map to `readonly=True` (without `cacheable`), matching apcore-toolkit 0.6.0+.

## [0.4.0] - 2026-07-15

Reachable role-based ACL governance for Flask routes + dependency uplift to the aligned apcore 0.26.0 / apcore-toolkit 0.10.0 / apcore-mcp 0.17.2 governance train. All tests pass.

### Added

- **ACL demo (`examples/acl_demo/`)** — runnable Flask app showing apcore Access Control List enforcement on module calls, matching the shared cross-integration contract: an `acl.yaml` (admins may call anything; `orders.list` public; else denied), routes that map `ACLDeniedError` → HTTP 403, and an `X-Roles` demo auth shortcut mapped to an apcore `Identity` via `FlaskContextFactory`. Covered end-to-end by `tests/test_acl_demo.py` (4 cases: admin allowed, anonymous/non-admin denied, public read).

### Fixed

- **`FlaskContextFactory` dropped roles** — it built `Identity(id=..., type="user")` without forwarding the user's roles, so apcore ACL rules keyed on `roles` (e.g. `roles: [admin]`) **never matched** and role-based access control silently did nothing from Flask routes. Roles are now propagated from `g.user.roles` / flask-login `current_user.roles` into `Identity(roles=...)`.
- **Package scanning aborted on Flask `g` / `request` members** — `_scan_packages_for_modules` called `hasattr(obj, "apcore_module")` on every module member; Flask's `g` / `request` are werkzeug `LocalProxy` objects that raise `RuntimeError` (not `AttributeError`) on attribute access outside an app context, so `hasattr` propagated and **aborted the scan mid-way**, silently dropping every `@module` function alphabetically after `g`. The scan now skips members that raise on attribute access.

### Changed

- **Dependency floors raised to the aligned governance train**: `apcore >= 0.26.0` (was `>= 0.14.0`; Execution Policy §7.9, governance events, no-handler fail-loud), `apcore-toolkit >= 0.10.0` (was `>= 0.2.0`), `apcore-mcp >= 0.17.2` (was `>= 0.10.0`; elicitation approval now sends a non-empty renderable schema).
- Trace-id test expectations updated for apcore 0.26's 32-char hex `trace_id` (previously a 36-char dash-separated UUID).

## [0.3.1] - 2026-03-22

### Changed
- Rebrand: aipartnerup → aiperceivable

## [0.3.0] - 2026-02-28

### Added
- JWT authentication for MCP endpoints: `--jwt-secret`, `--jwt-algorithm`, `--jwt-audience`, `--jwt-issuer` CLI flags and corresponding `APCORE_SERVE_JWT_SECRET`, `APCORE_SERVE_JWT_ALGORITHM`, `APCORE_SERVE_JWT_AUDIENCE`, `APCORE_SERVE_JWT_ISSUER` config settings (requires `apcore-mcp>=0.7.0`, HTTP transports only).
- Minimum secret length validation (16+ characters) for HMAC algorithms (HS256/HS384/HS512).

### Changed
- Bump `apcore-mcp` optional dependency from `>=0.6.0` to `>=0.7.0`.

## [0.2.1] - 2026-02-27

### Added
- Pydantic model flattening for registered modules in Apcore.
- Factory pattern example and new configuration options in README.

### Changed
- License changed to Apache-2.0.
- Refactored explorer functionality and settings.

## [0.2.0] - 2026-02-25

### Added
- MCP Serve Explorer passthrough: `--explorer`, `--explorer-prefix`, `--allow-execute` CLI flags and corresponding `APCORE_SERVE_EXPLORER`, `APCORE_SERVE_EXPLORER_PREFIX`, `APCORE_SERVE_ALLOW_EXECUTE` config settings, forwarded to `apcore_mcp.serve()`.

### Fixed
- Preserve `http_method` and `url_rule` in RegistryWriter metadata.
- Serialize Pydantic models correctly in call endpoint output.

### Changed
- Remove Flask Blueprint Explorer (`/apcore/` routes, `flask_apcore.web` module, `APCORE_EXPLORER_*` config settings) in favour of the apcore-mcp Tool Explorer available via `flask apcore serve --explorer`.
- Remove JSON / OpenAPI output writers (superseded by apcore-mcp explorer).
- Bump `apcore-mcp` optional dependency from `>=0.4.0` to `>=0.5.1`.

## [0.1.0] - 2026-02-23

### Added
- Initial release of `flask-apcore`.
- Flask extension for apcore AI-Perceivable Core integration.
- App-scoped Registry, Executor, and ContextFactory wrappers following Flask multi-app best practices.
- Direct registration of scanned modules into the apcore Registry via `RegistryWriter`.
- Support for user and observability middlewares, ACL, and executor config.
- Schema backends for Marshmallow, Pydantic, and type hints.
- Comprehensive test suite including async test support.
- Developer tooling: pytest, pytest-flask, pytest-asyncio, ruff, mypy, pre-commit, coverage.
