"""
Custom exceptions for the Team Project Planner API.
"""


class ValidationError(Exception):
    """Raised when input validation fails or constraints are violated."""
    pass


class NotFoundError(Exception):
    """Raised when a requested resource is not found."""
    pass


class DuplicateError(Exception):
    """Raised when trying to create a resource with a duplicate unique field."""
    pass


class OperationNotAllowedError(Exception):
    """Raised when an operation violates business rules."""
    pass
