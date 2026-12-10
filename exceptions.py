from fastapi import Request, status
from fastapi.responses import JSONResponse


class DeliveryServiceError(Exception):
    """Base class for every error this service reports over HTTP."""

    status_code: int = status.HTTP_400_BAD_REQUEST

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class UnauthorizedError(DeliveryServiceError):
    """Gateway identity headers are missing or malformed."""

    status_code = status.HTTP_401_UNAUTHORIZED


class ForbiddenError(DeliveryServiceError):
    """Authenticated user is not allowed to perform the operation."""

    status_code = status.HTTP_403_FORBIDDEN


class NotFoundError(DeliveryServiceError):
    status_code = status.HTTP_404_NOT_FOUND


class BusinessRuleError(DeliveryServiceError):
    """Domain rule of the delivery context rejected the operation."""


class UpstreamServiceError(DeliveryServiceError):
    """A neighbouring service is unreachable or answered with an error."""

    status_code = status.HTTP_502_BAD_GATEWAY


async def handle_delivery_service_error(
    _request: Request,
    exc: DeliveryServiceError,
) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"error": exc.message})
