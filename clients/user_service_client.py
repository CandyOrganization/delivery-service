"""Client of user-service.

Contracts are fixed in the migration plan; this service requires exactly these
four internal endpoints and never reads user-service tables directly.
"""

from collections.abc import Sequence
from typing import Protocol, TypeVar
from uuid import UUID

from pydantic import BaseModel, TypeAdapter, ValidationError

from clients.http_api import HttpApi
from exceptions import UpstreamServiceError
from schemas.upstream import (
    CompanySnapshot,
    DriverProfileSnapshot,
    EmployeeSnapshot,
    UserSnapshot,
)

SnapshotT = TypeVar("SnapshotT", bound=BaseModel)

_EMPLOYEES: TypeAdapter[list[EmployeeSnapshot]] = TypeAdapter(list[EmployeeSnapshot])


class UserServiceClient(Protocol):
    async def get_user(self, user_id: UUID) -> UserSnapshot | None: ...

    async def get_driver_profile(
        self, user_id: UUID
    ) -> DriverProfileSnapshot | None: ...

    async def get_employees(
        self, employee_ids: Sequence[UUID]
    ) -> list[EmployeeSnapshot]: ...

    async def get_company(self, company_id: UUID) -> CompanySnapshot | None: ...


class HttpUserServiceClient:
    def __init__(self, api: HttpApi) -> None:
        self._api = api

    async def get_user(self, user_id: UUID) -> UserSnapshot | None:
        data = await self._api.get(f"/internal/users/{user_id}")
        return _validate_model(UserSnapshot, data, f"пользователь {user_id}")

    async def get_driver_profile(self, user_id: UUID) -> DriverProfileSnapshot | None:
        data = await self._api.get(f"/internal/users/{user_id}/driver-profile")
        return _validate_model(
            DriverProfileSnapshot, data, f"профиль водителя {user_id}"
        )

    async def get_employees(
        self, employee_ids: Sequence[UUID]
    ) -> list[EmployeeSnapshot]:
        if not employee_ids:
            return []
        params = {"ids": ",".join(str(employee_id) for employee_id in employee_ids)}
        data = await self._api.get("/internal/employees", params=params)
        if data is None:
            return []
        try:
            return _EMPLOYEES.validate_python(data)
        except ValidationError as exc:
            raise _contract_error("список сотрудников") from exc

    async def get_company(self, company_id: UUID) -> CompanySnapshot | None:
        data = await self._api.get(f"/internal/companies/{company_id}")
        return _validate_model(CompanySnapshot, data, f"компания {company_id}")


def _validate_model(
    model: type[SnapshotT],
    data: object,
    what: str,
) -> SnapshotT | None:
    if data is None:
        return None
    try:
        return model.model_validate(data)
    except ValidationError as exc:
        raise _contract_error(what) from exc


def _contract_error(what: str) -> UpstreamServiceError:
    return UpstreamServiceError(f"user-service вернул некорректный ответ: {what}")
