from typing import Any

import httpx

from exceptions import UpstreamServiceError

NOT_FOUND = 404
CLIENT_ERROR = 400


class HttpApi:
    """Thin JSON wrapper over a shared `httpx.AsyncClient`.

    `get` maps 404 to `None` (a lookup that found nothing). `post` treats 404 as
    an error, because calling an action on a missing resource is never silent
    success. Any other failure becomes an `UpstreamServiceError`, so callers can
    decide whether to degrade or abort.
    """

    def __init__(self, http: httpx.AsyncClient, base_url: str, name: str) -> None:
        self._http = http
        self._base_url = base_url.rstrip("/")
        self._name = name

    async def get(self, path: str, params: dict[str, str] | None = None) -> Any:
        return await self._request("GET", path, params=params, missing_is_none=True)

    async def post(self, path: str, json: Any = None) -> Any:
        return await self._request("POST", path, json=json, missing_is_none=False)

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, str] | None = None,
        json: Any = None,
        missing_is_none: bool,
    ) -> Any:
        url = f"{self._base_url}{path}"
        try:
            response = await self._http.request(method, url, params=params, json=json)
        except httpx.HTTPError as exc:
            raise UpstreamServiceError(
                f"{self._name} недоступен: {exc.__class__.__name__}"
            ) from exc
        if response.status_code == NOT_FOUND and missing_is_none:
            return None
        if response.status_code >= CLIENT_ERROR:
            raise UpstreamServiceError(
                f"{self._name} вернул код {response.status_code} для {path}"
            )
        if not response.content:
            return None
        return response.json()
