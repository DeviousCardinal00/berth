"""Shared validation exceptions and error payloads."""

from __future__ import annotations

from typing import Any


class DomainError(Exception):
    """Base class for domain-level validation and business errors."""

    def __init__(self, message: str, *, code: str = "domain_error", detail: Any = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.detail = detail


class NotFoundError(DomainError):
    def __init__(self, message: str = "Resource not found", **kw: Any):
        super().__init__(message, code="not_found", **kw)


class ConflictError(DomainError):
    def __init__(self, message: str = "Resource conflict", **kw: Any):
        super().__init__(message, code="conflict", **kw)


class ValidationError(DomainError):
    def __init__(self, message: str = "Validation failed", **kw: Any):
        super().__init__(message, code="validation_error", **kw)


class AuthorizationError(DomainError):
    def __init__(self, message: str = "Not authorized", **kw: Any):
        super().__init__(message, code="unauthorized", **kw)


class BusinessRuleError(DomainError):
    def __init__(self, message: str = "Business rule violated", **kw: Any):
        super().__init__(message, code="business_rule", **kw)
