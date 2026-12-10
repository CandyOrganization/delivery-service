"""DTOs of the neighbouring services this service consumes.

Contracts are fixed in MIGRATION_PLAN 4.2 / 4.6 and are camelCase on the wire.
"""

from uuid import UUID

from models.enums import UserRole
from schemas.common import ApiModel


class UserSnapshot(ApiModel):
    """`GET /internal/users/{id}`."""

    id: UUID
    email: str | None = None
    role: UserRole
    is_admin: bool = False
    company_id: UUID | None = None
    employee_id: UUID | None = None


class DriverProfileSnapshot(ApiModel):
    """`GET /internal/users/{id}/driver-profile`."""

    user_id: UUID
    employee_id: UUID | None = None
    company_id: UUID | None = None
    full_name: str | None = None
    phone: str | None = None


class EmployeeSnapshot(ApiModel):
    """One item of `GET /internal/employees?ids=`."""

    id: UUID
    company_id: UUID | None = None
    full_name: str | None = None
    phone: str | None = None
    employee_number: str | None = None


class CompanySnapshot(ApiModel):
    """`GET /internal/companies/{id}`."""

    id: UUID
    inn: str | None = None
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    address: str | None = None
    description: str | None = None
    company_type: str | None = None
