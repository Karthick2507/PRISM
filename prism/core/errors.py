"""
Unified error handling for all PRISM components.
Ensures consistent error contracts across the entire codebase.
"""


class PrismError(Exception):
    """Base exception for all PRISM errors"""

    def __init__(self, component: str, operation: str, message: str, is_retriable: bool = False):
        self.component = component
        self.operation = operation
        self.is_retriable = is_retriable
        super().__init__(f"[{component}.{operation}] {message}")


class ValidationError(PrismError):
    """Raised when input validation fails"""

    def __init__(self, component: str, operation: str, message: str):
        super().__init__(component, operation, f"Validation failed: {message}", is_retriable=False)


class TimeoutError(PrismError):
    """Raised when operation exceeds timeout"""

    def __init__(self, component: str, operation: str, timeout_seconds: int):
        super().__init__(
            component,
            operation,
            f"Operation exceeded {timeout_seconds}s timeout",
            is_retriable=True,
        )


class DependencyError(PrismError):
    """Raised when dependency resolution fails"""

    def __init__(self, component: str, operation: str, message: str):
        super().__init__(component, operation, f"Dependency error: {message}", is_retriable=False)


class ExecutionError(PrismError):
    """Raised when step execution fails"""

    def __init__(self, component: str, operation: str, message: str, is_retriable: bool = False):
        super().__init__(component, operation, f"Execution error: {message}", is_retriable=is_retriable)


class IdempotencyError(PrismError):
    """Raised when idempotency cannot be guaranteed"""

    def __init__(self, component: str, operation: str, message: str):
        super().__init__(component, operation, f"Idempotency error: {message}", is_retriable=False)
