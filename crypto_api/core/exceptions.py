"""Transport-agnostic domain exceptions for business and persistence layers."""


class DomainError(Exception):
    """Base exception for all domain and application service errors."""

    def __init__(self, message: str, *, code: str = "domain_error") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


class ResourceNotFoundError(DomainError):
    """Raised when a requested resource does not exist or is not accessible."""

    def __init__(self, message: str = "Not found") -> None:
        super().__init__(message, code="not_found")


class InvalidOperationError(DomainError):
    """Raised when a domain invariant or business rule is violated."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code="invalid_operation")


class ConflictError(DomainError):
    """Raised on database integrity, locking, or state conflicts."""

    def __init__(self, message: str = "Duplicate or conflicting data") -> None:
        super().__init__(message, code="conflict")
