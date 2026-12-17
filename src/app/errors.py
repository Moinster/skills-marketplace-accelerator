"""Domain errors. Each maps to one HTTP status and one MCP error code."""


class MarketplaceError(Exception):
    status = 400
    code = "bad_request"

    def __init__(self, message: str, details: dict | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}

    def to_dict(self) -> dict:
        body = {"error": self.code, "message": self.message}
        if self.details:
            body["details"] = self.details
        return body


class BadRequest(MarketplaceError):
    status = 400
    code = "bad_request"


class Unauthorized(MarketplaceError):
    status = 401
    code = "unauthorized"


class Forbidden(MarketplaceError):
    status = 403
    code = "forbidden"


class NotFound(MarketplaceError):
    """Used for both "does not exist" and "not accessible" so callers cannot probe for hidden items."""

    status = 404
    code = "not_found"


class Conflict(MarketplaceError):
    status = 409
    code = "conflict"
