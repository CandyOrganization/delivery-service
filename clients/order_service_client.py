"""Client of order-service.

order-service is migrated after this service, so the only thing it must support
is marking an order as shipped once a driver has been assigned.
"""

from typing import Protocol
from uuid import UUID

from clients.http_api import HttpApi
from exceptions import UpstreamServiceError

NOT_SHIPPED_ERROR = "Не удалось перевести заказ в статус Shipped"


class OrderServiceClient(Protocol):
    async def mark_shipped(self, order_id: UUID) -> None: ...


class HttpOrderServiceClient:
    def __init__(self, api: HttpApi) -> None:
        self._api = api

    async def mark_shipped(self, order_id: UUID) -> None:
        path = f"/internal/orders/{order_id}/mark-shipped"
        try:
            await self._api.post(path)
        except UpstreamServiceError as exc:
            raise UpstreamServiceError(f"{NOT_SHIPPED_ERROR}: {exc.message}") from exc
