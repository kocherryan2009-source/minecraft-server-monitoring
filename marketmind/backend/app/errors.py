"""Domain errors. Messages are shown to users, so they must never contain secrets."""


class AppError(Exception):
    status_code = 500
    code = "internal_error"

    def __init__(self, message: str, details: list[str] | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or []


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


class ConflictError(AppError):
    status_code = 409
    code = "conflict"


class DataValidationError(AppError):
    status_code = 422
    code = "invalid_data"


class PayloadTooLargeError(AppError):
    status_code = 413
    code = "file_too_large"


class ProviderNotConfiguredError(AppError):
    status_code = 409
    code = "provider_not_configured"


class ProviderUnavailableError(AppError):
    status_code = 502
    code = "provider_unavailable"


class RateLimitedError(AppError):
    status_code = 429
    code = "rate_limited"
