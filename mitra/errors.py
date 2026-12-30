"""Expected, user-safe errors shared by the API and assistant services."""


class ServiceError(Exception):
    code = "service_error"
    status_code = 500


class MissingApiKeyError(ServiceError):
    code = "missing_api_key"
    status_code = 503


class GeminiUnavailableError(ServiceError):
    code = "gemini_unavailable"
    status_code = 503


class GeminiNetworkError(ServiceError):
    code = "gemini_network_error"
    status_code = 503


class GeminiApiError(ServiceError):
    code = "gemini_api_error"
    status_code = 502


class InvalidActionInput(ValueError):
    """Raised when an action's parameters are unsafe or malformed."""


class ActionExecutionError(RuntimeError):
    """Raised when an allowed action cannot be completed."""
