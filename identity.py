from dataclasses import dataclass
from uuid import UUID

from exceptions import UnauthorizedError
from models.enums import UserRole

USER_ID_HEADER = "X-User-Id"
USER_ROLE_HEADER = "X-User-Role"
COMPANY_ID_HEADER = "X-Company-Id"
USER_EMAIL_HEADER = "X-User-Email"


@dataclass(frozen=True, slots=True)
class Identity:
    """Caller identity as asserted by auth-gateway.

    The gateway validates the JWT and overwrites these headers, so the service
    trusts them and does not parse tokens itself (MIGRATION_PLAN 3.1).
    """

    user_id: UUID
    role: UserRole
    company_id: UUID | None
    email: str | None

    def require_company_id(self) -> UUID:
        if self.company_id is None:
            raise UnauthorizedError(f"Заголовок {COMPANY_ID_HEADER} не передан")
        return self.company_id


def parse_identity(
    user_id: str | None,
    role: str | None,
    company_id: str | None,
    email: str | None,
) -> Identity:
    """Build `Identity` from raw header values."""
    return Identity(
        user_id=_parse_uuid(user_id, USER_ID_HEADER),
        role=_parse_role(role),
        company_id=_parse_optional_uuid(company_id, COMPANY_ID_HEADER),
        email=email,
    )


def _parse_uuid(value: str | None, header: str) -> UUID:
    parsed = _parse_optional_uuid(value, header)
    if parsed is None:
        raise UnauthorizedError(f"Заголовок {header} не передан")
    return parsed


def _parse_optional_uuid(value: str | None, header: str) -> UUID | None:
    if value is None or not value.strip():
        return None
    try:
        return UUID(value)
    except ValueError as exc:
        raise UnauthorizedError(
            f"Заголовок {header} содержит некорректный UUID"
        ) from exc


def _parse_role(value: str | None) -> UserRole:
    if value is None or not value.strip():
        raise UnauthorizedError(f"Заголовок {USER_ROLE_HEADER} не передан")
    try:
        return UserRole(value.strip())
    except ValueError as exc:
        raise UnauthorizedError(f"Неизвестная роль пользователя: {value}") from exc
