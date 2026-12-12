"""Async HTTP client for communicating with the Contractor CRM REST API."""

import os
from typing import Any, Dict, Optional

import httpx


class CRMAPIError(RuntimeError):
    """Raised when the Contractor CRM API returns an error or is unreachable."""


class CRMClient:
    """Thin async wrapper around the Contractor CRM FastAPI endpoints."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        timeout: float = 15.0,
        transport: Optional[httpx.AsyncBaseTransport] = None,
    ) -> None:
        raw_url = base_url or os.getenv("CRM_API_URL", "http://host.docker.internal:8000")
        if not raw_url.startswith(("http://", "https://")):
            raw_url = f"http://{raw_url}"
        self.base_url = raw_url.rstrip("/")
        self.timeout = timeout
        self.transport = transport

    def _build_http_client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
            transport=self.transport,
            headers={"Accept": "application/json"},
        )

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
    ) -> Any:
        clean_params = {k: v for k, v in (params or {}).items() if v is not None}
        try:
            async with self._build_http_client() as client:
                response = await client.request(
                    method=method,
                    url=path,
                    params=clean_params or None,
                    json=json_body,
                )
        except httpx.RequestError as exc:
            raise CRMAPIError(
                f"Unable to reach Contractor CRM API at {self.base_url}: {exc}"
            ) from exc

        if response.status_code == 204:
            return {"deleted": True}

        data: Any
        try:
            data = response.json()
        except ValueError:
            data = response.text

        if response.is_error:
            detail = data.get("detail") if isinstance(data, dict) else data
            raise CRMAPIError(f"CRM API error ({response.status_code}): {detail}")

        return data

    async def health(self) -> Dict[str, Any]:
        return await self._request("GET", "/health")

    async def list_contractors(
        self,
        *,
        q: Optional[str] = None,
        status: Optional[str] = None,
        specialty: Optional[str] = None,
        country: Optional[str] = None,
        tax_classification: Optional[str] = None,
        min_rate: Optional[float] = None,
        max_rate: Optional[float] = None,
        sort_by: str = "id",
        sort_order: str = "asc",
        page: int = 1,
        page_size: int = 25,
    ) -> Dict[str, Any]:
        return await self._request(
            "GET",
            "/api/v1/contractors",
            params={
                "q": q,
                "status": status,
                "specialty": specialty,
                "country": country,
                "tax_classification": tax_classification,
                "min_rate": min_rate,
                "max_rate": max_rate,
                "sort_by": sort_by,
                "sort_order": sort_order,
                "page": page,
                "page_size": page_size,
            },
        )

    async def get_contractor_stats(self) -> Dict[str, Any]:
        return await self._request("GET", "/api/v1/contractors/stats")

    async def get_contractor_by_id(self, contractor_id: int) -> Dict[str, Any]:
        return await self._request("GET", f"/api/v1/contractors/{contractor_id}")

    async def get_contractor_by_code(self, contractor_code: str) -> Dict[str, Any]:
        clean_code = contractor_code.strip().upper()
        return await self._request("GET", f"/api/v1/contractors/by-code/{clean_code}")

    async def create_contractor(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return await self._request("POST", "/api/v1/contractors", json_body=payload)

    async def update_contractor(self, contractor_id: int, updates: Dict[str, Any]) -> Dict[str, Any]:
        clean_updates = {k: v for k, v in updates.items() if v is not None}
        if not clean_updates:
            raise CRMAPIError("Provide at least one field to update.")
        return await self._request("PATCH", f"/api/v1/contractors/{contractor_id}", json_body=clean_updates)

    async def delete_contractor(self, contractor_id: int) -> Dict[str, Any]:
        await self._request("DELETE", f"/api/v1/contractors/{contractor_id}")
        return {"deleted": True, "contractor_id": contractor_id}
