"""Domain enums persisted and exposed by the service."""

from enum import StrEnum


class CargoStatus(StrEnum):
    """Lifecycle of a cargo.

    Wire values must stay byte-identical to the monolith `CargoStatus`:
    the external `logistic-service` tracks cargos by these strings.
    """

    NOT_ASSIGNED_TO_LOGISTIC_COMPANY = "NotAssignedToLogisticCompany"
    AWAITING_TRANSPORTATION = "AwaitingTransportation"
    PICKED_UP_FROM_PRODUCTION = "PickedUpFromProduction"
    DELIVERED = "Delivered"
    CANCELLED = "Cancelled"


ACTIVE_CARGO_STATUSES: frozenset[CargoStatus] = frozenset(
    {
        CargoStatus.AWAITING_TRANSPORTATION,
        CargoStatus.PICKED_UP_FROM_PRODUCTION,
    }
)


class UserRole(StrEnum):
    """Roles issued by auth-service and forwarded by the gateway."""

    MANAGER = "Manager"
    DISPATCHER = "Dispatcher"
    COORDINATOR = "Coordinator"
    DRIVER = "Driver"
