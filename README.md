# flask-apcore

Flask Extension for [APCore Kit](https://github.com/apstack/apcore-kit) (`apcore-kit`, targeting APCore 0.35) integration. Expose your Flask routes as MCP tools with auto-discovery, Pydantic schema inference, and built-in observability.

## Features

- **Route scanning** -- auto-discover Flask routes and convert them to apcore modules
- **Annotation inference** -- `GET` -> readonly+cacheable, `DELETE` -> destructive, `PUT` -> idempotent
- **Pydantic schema inference** -- input/output schemas extracted from type hints automatically
- **Docstring enrichment** -- parameter descriptions from docstrings injected into JSON Schema
- **`@module` decorator** -- define standalone AI-callable modules with full schema enforcement
- **YAML binding** -- zero-code module definitions via external `.binding.yaml` files
- **Python output** -- generate `@module`-decorated Python files from scanned routes
- **MCP server** -- stdio and streamable-http transports via `flask apcore serve`
- **Observability** -- metrics, structured logging, error history, usage tracking, and threshold alerts via Step 11 `OutcomeObserver`s (in-tree tracing is retired; use standard OpenTelemetry)
- **System modules** -- built-in health, manifest, usage, and control modules from `apcore_kit.ops`
- **Input validation** -- validate tool inputs against Pydantic schemas before execution
- **CLI-first workflow** -- `flask apcore scan` + `flask apcore serve` for zero-intrusion integration
- **MCP Tool Explorer** -- browser UI for inspecting modules via `flask apcore serve --explorer`
- **JWT authentication** -- protect MCP endpoints with Bearer tokens via `--jwt-secret`
- **Approval system** -- require approval for destructive operations via `--approval`
- **AI enhancement** -- enrich module metadata using local SLMs via `--ai-enhance`
- **Unified entry point** -- `Apcore` class provides property-based access to all components

## Requirements

- Python >= 3.11
- Flask >= 3.1.3
- `apcore-kit[toolkit] >= 0.3.0` (targets APCore 0.35; includes pydantic and PyYAML)
- pydantic >= 2.14.4
- PyYAML >= 6.0.5
- `apcore-kit[mcp] >= 0.3.0` (optional, required for `flask apcore serve`)

The apcore floors track the paired **APCore 0.35 / APCore Kit 0.3** release train.
`apcore-kit` re-exports Core from `apcore_kit.core`, so one install is enough
for both the runtime and the toolkit adapters.

## Installation

```bash
# Core
pip install flask-apcore

# With MCP server support (required for `flask apcore serve`)
pip install flask-apcore[mcp]

# With CLI / framework extras as needed
pip install flask-apcore[cli,smorest,restx]

# All optional extras
pip install flask-apcore[all]
```

## Quick Start

### 1. Add Apcore to your Flask app

```python
from flask import Flask
from flask_apcore import Apcore

app = Flask(__name__)
apcore = Apcore(app)

@app.route("/greet/<name>", methods=["GET"])
def greet(name: str) -> dict:
    """Greet a user by name."""
    return {"message": f"Hello, {name}!"}
```

Or use the **factory pattern**:

```python
from flask import Flask
from flask_apcore import Apcore

apcore = Apcore()

def create_app():
    app = Flask(__name__)
    # ... register routes / blueprints ...
    apcore.init_app(app)
    return app
```

### 2. Scan routes and start MCP server

```bash
export FLASK_APP=app.py

# Scan Flask routes -> register as apcore modules
flask apcore scan

# Start MCP server (stdio, for Claude Desktop / Cursor)
flask apcore serve
```

That's it. Your Flask routes are now MCP tools.

### 3. Unified entry point

The `Apcore` instance provides property-based access to all components:

```python
apcore = Apcore(app)

with app.app_context():
    # Properties
    apcore.registry           # Registry
    apcore.executor           # Executor (lazy-created)
    apcore.settings           # ApcoreSettings
    apcore.metrics            # MetricsCollector | None
    apcore.events             # EventEmitter | None
    apcore.error_history      # ErrorHistory | None
    apcore.usage              # Core perception UsageCollector | None

    # Convenience methods
    apcore.call("task_stats.v1")
    apcore.validate("task_stats.v1", {"key": "value"})
    apcore.list_modules(tags=["api"])
    apcore.describe("task_stats.v1")
```

### 4. Connect an MCP client

For **Claude Desktop**, add to your config:

```json
{
  "mcpServers": {
    "my-flask-app": {
      "command": "flask",
      "args": ["apcore", "serve"],
      "env": { "FLASK_APP": "app.py" }
    }
  }
}
```

For **HTTP transport** (remote access):

```bash
flask apcore serve --http --host 0.0.0.0 --port 9100
```

## Integration Paths

flask-apcore supports three ways to define AI-perceivable modules:

### Route Scanning (zero-intrusion)

Scan existing Flask routes without modifying any code:

```bash
# Direct registration (in-memory)
flask apcore scan

# Generate YAML binding files (persistent)
flask apcore scan --output yaml --dir ./apcore_modules

# Generate Python module files
flask apcore scan --output python --dir ./apcore_modules

# Preview without side effects
flask apcore scan --dry-run

# Filter routes by regex
flask apcore scan --include "user.*" --exclude ".*delete"

# AI-enhanced module descriptions (requires APCORE_AI_ENABLED)
flask apcore scan --ai-enhance

# Verify written output
flask apcore scan --output yaml --verify
```

### `@module` Decorator (precise control)

Define standalone modules with full schema enforcement:

```python
from flask_apcore import Apcore, module
from pydantic import BaseModel

class SummaryResult(BaseModel):
    total: int
    active: int

@module(id="user_stats.v1", tags=["analytics"])
def user_stats() -> SummaryResult:
    """Return user statistics."""
    return SummaryResult(total=100, active=42)

app = Flask(__name__)
app.config["APCORE_MODULE_PACKAGES"] = ["myapp.modules"]
Apcore(app)
```

### YAML Binding (zero-code)

Define modules externally in `.binding.yaml` files:

```yaml
# apcore_modules/greet.binding.yaml
bindings:
  - module_id: greet.get
    target: app.greet
    description: "Greet a user by name"
```

Set `APCORE_AUTO_DISCOVER=True` (default) to load bindings on startup.

## CLI Commands

### `flask apcore scan`

Scan Flask routes and generate apcore module definitions.

```
Options:
  -s, --source [auto|native|smorest|restx]  Scanner source (default: auto)
  -o, --output [yaml|python]                Output format; omit for direct registration
  -d, --dir PATH                            Output directory (default: APCORE_MODULE_DIR)
  --dry-run                                 Preview without writing or registering
  --include REGEX                           Only include matching module IDs
  --exclude REGEX                           Exclude matching module IDs
  --ai-enhance                              AI-enhance module metadata (requires APCORE_AI_ENABLED)
  --verify                                  Verify written output
```

### `flask apcore serve`

Start an MCP server exposing registered modules as tools.

```
Options:
  --stdio                  Use stdio transport (default)
  --http                   Use streamable-http transport
  --host TEXT              HTTP host (default: 127.0.0.1)
  -p, --port INT           HTTP port (default: 9100)
  --name TEXT              MCP server name (default: apcore-mcp)
  --validate-inputs        Validate tool inputs against schemas
  --log-level [DEBUG|INFO|WARNING|ERROR]

  Module Filtering:
  --tags TEXT              Comma-separated tags to filter modules
  --prefix TEXT            Module ID prefix filter

  Explorer:
  --explorer               Enable the MCP Tool Explorer UI
  --explorer-prefix TEXT   URL prefix for explorer (default: /explorer)
  --allow-execute          Allow Try-it execution in the explorer
  --explorer-title TEXT    Page title for Explorer UI
  --explorer-project-name  Project name shown in Explorer footer
  --explorer-project-url   Project URL shown in Explorer footer

  Authentication:
  --jwt-secret TEXT        JWT secret key for MCP auth (HTTP only)
  --jwt-algorithm ALGO     JWT signing algorithm (default: HS256)
  --jwt-audience TEXT      Expected JWT audience claim
  --jwt-issuer TEXT        Expected JWT issuer claim
  --require-auth/--no-require-auth  Require auth for all requests (default: True)
  --exempt-paths TEXT      Comma-separated paths exempt from auth

  Execution:
  --approval [off|elicit|auto-approve|always-deny]  Approval mode (default: off)
  --output-formatter TEXT  Output formatter dotted path (e.g., apcore_kit.toolkit.to_markdown)
```

## Configuration

All settings use the `APCORE_` prefix in `app.config`:

```python
app.config.update(
    # Core
    APCORE_AUTO_DISCOVER=True,          # Auto-load bindings and @module packages
    APCORE_MODULE_DIR="apcore_modules/",# Directory for binding files
    APCORE_BINDING_PATTERN="*.binding.yaml",  # Glob pattern for binding files
    APCORE_MODULE_PACKAGES=[],          # Python packages to scan for @module functions
    APCORE_SCANNER_SOURCE="auto",       # Scanner: auto, native, smorest, restx

    # System Modules (apcore 0.11.0+)
    APCORE_SYS_MODULES_ENABLED=False,   # Enable system modules (health, manifest, usage, control)
    APCORE_SYS_MODULES_EVENTS_ENABLED=False,  # Enable event system for platform notifications

    # Middleware & Execution
    APCORE_MIDDLEWARES=[],              # Step 11 OutcomeObserver dotted paths (legacy Middleware removed in 0.35)
    APCORE_ACL_PATH=None,              # ACL file path (wrapped in ACLAuthorizer for the governed Executor)
    APCORE_CONTEXT_FACTORY=None,       # Custom ContextFactory dotted path
    APCORE_EXECUTOR_CONFIG=None,       # Executor config dict compiled to Core ExecutorSettings
    APCORE_EXTENSIONS=[],              # Extension plugin dotted paths

    # MCP Server
    APCORE_SERVE_TRANSPORT="stdio",     # Transport: stdio, streamable-http, sse
    APCORE_SERVE_HOST="127.0.0.1",      # HTTP host
    APCORE_SERVE_PORT=9100,             # HTTP port
    APCORE_SERVER_NAME="apcore-mcp",    # MCP server name
    APCORE_SERVER_VERSION=None,         # MCP server version string
    APCORE_SERVE_VALIDATE_INPUTS=False, # Validate inputs against schemas
    APCORE_SERVE_LOG_LEVEL=None,        # Log level: DEBUG, INFO, WARNING, ERROR
    APCORE_SERVE_TAGS=None,             # Filter modules by tags (list of strings)
    APCORE_SERVE_PREFIX=None,           # Filter modules by ID prefix

    # MCP Authentication
    APCORE_SERVE_JWT_SECRET=None,            # JWT secret key (enables auth when set)
    APCORE_SERVE_JWT_ALGORITHM="HS256",      # Signing algorithm
    APCORE_SERVE_JWT_AUDIENCE=None,          # Expected audience claim
    APCORE_SERVE_JWT_ISSUER=None,            # Expected issuer claim
    APCORE_SERVE_REQUIRE_AUTH=True,          # Require auth for all requests
    APCORE_SERVE_EXEMPT_PATHS=None,          # Paths exempt from auth (list of strings)

    # MCP Approval
    APCORE_SERVE_APPROVAL="off",             # Approval mode: off, elicit, auto-approve, always-deny
    APCORE_SERVE_OUTPUT_FORMATTER=None,      # Output formatter dotted path (e.g. apcore_kit.toolkit.to_markdown)

    # MCP Tool Explorer
    APCORE_SERVE_EXPLORER=False,             # Enable Tool Explorer UI in MCP server
    APCORE_SERVE_EXPLORER_PREFIX="/explorer",# URL prefix for explorer
    APCORE_SERVE_ALLOW_EXECUTE=False,        # Allow Try-it execution in explorer
    APCORE_SERVE_EXPLORER_TITLE="MCP Tool Explorer",  # Explorer page title
    APCORE_SERVE_EXPLORER_PROJECT_NAME=None, # Project name in explorer footer
    APCORE_SERVE_EXPLORER_PROJECT_URL=None,  # Project URL in explorer footer

    # Observability
    APCORE_TRACING_ENABLED=False,       # Accepted but ignored in 0.35 (in-tree tracing retired; use OpenTelemetry)
    APCORE_TRACING_EXPORTER="stdout",   # Legacy setting (accepted, no effect)
    APCORE_TRACING_OTLP_ENDPOINT=None,  # Legacy setting (accepted, no effect)
    APCORE_TRACING_SERVICE_NAME="flask-apcore",  # Legacy setting (accepted, no effect)
    APCORE_METRICS_ENABLED=False,       # Enable metrics collection
    APCORE_METRICS_BUCKETS=None,        # Custom histogram buckets (list of floats)
    APCORE_LOGGING_ENABLED=False,       # Enable structured logging
    APCORE_LOGGING_FORMAT="json",       # Format: json, text
    APCORE_LOGGING_LEVEL="INFO",        # Level: trace, debug, info, warn, error, fatal

    # Scan Options
    APCORE_SCAN_AI_ENHANCE=False,       # AI-enhance scanned modules (requires APCORE_AI_ENABLED)
    APCORE_SCAN_VERIFY=False,           # Verify written output by default
)
```

## Observability

Enable metrics and structured logging:

```python
app.config.update(
    APCORE_METRICS_ENABLED=True,
    APCORE_LOGGING_ENABLED=True,
    APCORE_LOGGING_FORMAT="json",
)
```

When observability is enabled, the following Step 11 `OutcomeObserver`s are automatically wired into the Executor:

| Observer | Trigger | Purpose |
|---|---|---|
| `MetricsObserver` (`apcore_kit.ops`) | `METRICS_ENABLED` | Latency histograms, call counts |
| `LoggingObserver` (`apcore_kit.ops`) | `LOGGING_ENABLED` | Structured log entries |
| `ErrorHistoryObserver` (`apcore_kit.core.perception`) | Any of above | Ring buffer of recent errors |
| `UsageObserver` (`apcore_kit.core.perception`) | `METRICS_ENABLED` | Per-module usage stats |
| `ThresholdAlertObserver` (`apcore_kit.core.perception`) | `SYS_MODULES_EVENTS_ENABLED` + `METRICS_ENABLED` | Threshold-based event emission |

> **Tracing:** APCore 0.35 retired its in-tree tracing middleware and exporters.
> `APCORE_TRACING_*` settings remain accepted for configuration compatibility
> but do not wire a tracing observer. Configure a standard OpenTelemetry SDK
> in the host application for span export.

## System Modules

Enable built-in system modules for introspection and control:

```python
app.config.update(
    APCORE_SYS_MODULES_ENABLED=True,
    APCORE_SYS_MODULES_EVENTS_ENABLED=True,  # Optional: enable event system
)
```

This registers (`apcore_kit.ops.register_sys_modules`):
- `system.health.summary` / `system.health.module` — Health status
- `system.manifest.full` / `system.manifest.module` — Module introspection
- `system.usage.summary` / `system.usage.module` — Usage statistics
- `system.control.toggle_feature` / `system.control.update_config` / `system.control.reload_module` — Runtime control

## MCP Tool Explorer

The MCP Tool Explorer is a browser UI provided by [APCore Kit MCP](https://github.com/apstack/apcore-kit) for inspecting registered modules and executing them interactively.

> **Security:** HTTP/SSE MCP serving in APCore 0.35 requires mandatory remote governance: configure `APCORE_ACL_PATH` (default-deny authorizer) and JWT authentication (`--jwt-secret` / `APCORE_SERVE_JWT_SECRET`). The server compiles a fail-closed `BoundEntry` with an audit sink before it starts; without those inputs the network transport refuses to start. Local `stdio` serving remains available for single-principal use.

```bash
flask apcore serve --http --jwt-secret "change-me-in-production" \
    --explorer --allow-execute \
    --explorer-title "My API Tools" \
    --explorer-project-name "My Project"
```

Browse to `http://127.0.0.1:9100/explorer/` to view the interactive explorer with Try-it execution.

## JWT Authentication

Protect MCP endpoints with JWT Bearer tokens (requires `apcore-kit[mcp]>=0.3.0`; HTTP/SSE transports also require `APCORE_ACL_PATH` for remote governance):

```bash
flask apcore serve --http \
    --jwt-secret "change-me-in-production" \
    --jwt-algorithm HS256 \
    --jwt-audience my-api \
    --jwt-issuer https://auth.example.com \
    --explorer --allow-execute
```

When JWT is enabled:
- All MCP endpoints require a valid `Authorization: Bearer <token>` header
- The Explorer UI shows a token input field for authentication
- Local stdio serving can relax auth with `--no-require-auth`; HTTP/SSE remote governance requires mandatory authentication
- Use `--exempt-paths` to bypass auth for specific paths (governed network surfaces limit exemptions to `/health` and `/metrics`)

## Approval System

Require approval for module execution:

```bash
# Interactive approval via MCP elicitation
flask apcore serve --http --jwt-secret "change-me-in-production" --approval elicit

# Auto-approve all (testing)
flask apcore serve --http --jwt-secret "change-me-in-production" --approval auto-approve
```

In APCore 0.35, approval handlers implement the three-method `ApprovalHandler`
protocol (`request_approval`, `verify_approval`, `consume_approval`).
`auto-approve` and `always-deny` map to
`InMemoryApprovalHandler(default_decision="approved" | "rejected")`.
Custom policies subclass `InMemoryApprovalHandler` and override
`request_approval`.

## Docker Demo

A complete runnable demo is included in `examples/demo/`. It demonstrates the full pipeline: Flask CRUD routes with Pydantic schemas, route scanning, annotation inference, `@module` registration, MCP server, and observability.

```bash
cd examples/demo
docker compose up --build
```

See [examples/demo/README.md](examples/demo/README.md) for full details.

## Public API

```python
from flask_apcore import (
    Apcore,             # Flask Extension (unified entry point)
    module,             # @module decorator (apcore_kit.core.decorator)
    Registry,           # Module registry
    Executor,           # Governed module executor
    Context,            # Request context
    Identity,           # User identity
    ACL,                # Access control list (apcore_kit.config)
    ACLRule,            # ACL rule
    ACLAuthorizer,      # Core Authorizer adapter for ACL
    Config,             # Config Bus (apcore_kit.config)
    ModuleAnnotations,  # Behavioral hints (readonly, destructive, etc.)
    ModuleDescriptor,   # Module metadata
    FunctionModule,     # Module wrapper for functions
    PreflightResult,    # Preflight validation result
    # Approval system
    ApprovalHandler,
    InMemoryApprovalHandler,
    ApprovalRequest,
    ApprovalResult,
    # Events (apcore_kit.runtime)
    EventEmitter,
    EventSubscriber,
    ApCoreEvent,
    # Cancellation
    CancelToken,
    # Errors
    ModuleError,
    ModuleNotFoundError,
    ACLDeniedError,
    SchemaValidationError,
    InvalidInputError,
    # System modules (apcore_kit.ops)
    register_sys_modules,
)
```

### Migrating from APCore 0.33/0.34

- Dependencies move from `apcore` + `apcore-toolkit` + `apcore-mcp` (+ `apcore-cli` / `apcore-a2a`) to
  `apcore-kit[toolkit]` with `apcore-kit[mcp]` and `apcore-kit[cli]` extras.
- Imports move to `apcore_kit.core`, `apcore_kit.config`, `apcore_kit.runtime`,
  `apcore_kit.ops`, `apcore_kit.toolkit`, `apcore_kit.mcp`, and `apcore_kit.cli`.
- `Middleware`, `ExtensionManager`, `AutoApproveHandler`, `AlwaysDenyHandler`,
  tracing middleware/exporters, and `apcore.observability.*` were removed.
  `APCORE_MIDDLEWARES` now accepts Step 11 `OutcomeObserver` dotted paths;
  observability uses the observer classes listed above.
- ACLs are wrapped in `ACLAuthorizer` and supplied to `Executor(...)` at
  construction. `APCORE_EXECUTOR_CONFIG` is compiled into `ExecutorSettings`;
  retired `middleware` / `pipeline` keys fail with `CONFIG_INVALID`.
- `apcore.extension_manager` is removed. The `Apcore` extension stores
  `registry`, `executor`, `settings`, observers, and collectors in
  `app.extensions["apcore"]`.

## Development

```bash
git clone https://github.com/aiperceivable/flask-apcore.git
cd flask-apcore
pip install -e ".[dev,mcp]"
pytest
```

## License

Apache-2.0
