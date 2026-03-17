"""Structured error handling for the RFID Scanner application."""

import logging

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Application-level error with user-facing message and internal details."""

    def __init__(self, message: str, code: str = "UNKNOWN", status_code: int = 400, log_detail: str = None):
        self.message = message
        self.code = code
        self.status_code = status_code
        self.log_detail = log_detail
        super().__init__(message)


class NotFoundError(AppError):
    def __init__(self, message: str = "Ni najdeno.", log_detail: str = None):
        super().__init__(message, code="NOT_FOUND", status_code=404, log_detail=log_detail)


class ValidationError(AppError):
    def __init__(self, message: str, log_detail: str = None):
        super().__init__(message, code="VALIDATION", status_code=400, log_detail=log_detail)


class ConflictError(AppError):
    def __init__(self, message: str, log_detail: str = None):
        super().__init__(message, code="CONFLICT", status_code=409, log_detail=log_detail)
