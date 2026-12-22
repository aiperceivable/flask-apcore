"""flask-apcore: Flask Extension for APCore (apcore-kit) integration."""

from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _get_version

from apcore_kit.config import ACL, ACLAuthorizer, ACLRule, Config
from apcore_kit.core import (
    ACLDeniedError,
    ApprovalHandler,
    ApprovalRequest,
    ApprovalResult,
    CancelToken,
    Context,
    Executor,
    FunctionModule,
    Identity,
    InMemoryApprovalHandler,
    InvalidInputError,
    ModuleAnnotations,
    ModuleDescriptor,
    ModuleError,
    ModuleExample,
    ModuleNotFoundError,
    PreflightResult,
    Registry,
    SchemaValidationError,
)
from apcore_kit.core.decorator import module
from apcore_kit.ops import register_sys_modules
from apcore_kit.runtime import ApCoreEvent, EventEmitter, EventSubscriber

from flask_apcore.extension import Apcore


try:
    __version__ = _get_version("flask-apcore")
except PackageNotFoundError:
    __version__ = "unknown"

__all__ = [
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
