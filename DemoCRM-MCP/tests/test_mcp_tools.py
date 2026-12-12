"""Tests for the Contractor CRM MCP client and FastMCP tool registration."""

import asyncio
import json

import httpx
import pytest
from starlette.testclient import TestClient

from src.client import CRMAPIError, CRMClient
from src.server import mcp, resolve_transport


def _mock_transport(handler):
    return httpx.MockTransport(handler)


def test_registered_mcp_tools():
    tools = asyncio.run(mcp.list_tools())
    tool_names = {tool.name for tool in tools}
    assert tool_names == {
        "crm_health_check",
        "list_contractors",
        "get_contractor_stats",
        "get_contractor_by_id",
        "get_contractor_by_code",
        "create_contractor",
        "update_contractor",
        "delete_contractor",
    }


def test_transport_resolution_and_health_route(monkeypatch):
    monkeypatch.delenv("MCP_TRANSPORT", raising=False)
    monkeypatch.delenv("PORT", raising=False)
    assert resolve_transport() == "stdio"

    monkeypatch.setenv("PORT", "10000")
    assert resolve_transport() == "streamable-http"

    monkeypatch.setenv("MCP_TRANSPORT", "stdio")
    assert resolve_transport() == "stdio"

    client = CRMClient(base_url="contractor-crm-api:10000")
    assert client.base_url == "http://contractor-crm-api:10000"

    app = mcp.streamable_http_app()
    with TestClient(app) as test_client:
        health = test_client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"
        assert health.json()["mcp_endpoint"] == "/mcp"


def test_crm_client_requests_and_params():
    captured = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append((request.method, str(request.url), request.content.decode("utf-8")))
        if request.url.path == "/health":
            return httpx.Response(200, json={"status": "ok", "contractor_count": 1000})
        if request.url.path == "/api/v1/contractors" and request.method == "GET":
            return httpx.Response(200, json={"items": [], "total": 1000, "page": 1, "page_size": 10, "total_pages": 100})
        if request.url.path == "/api/v1/contractors/by-code/CTR-0042":
            return httpx.Response(200, json={"id": 42, "contractor_code": "CTR-0042"})
        if request.url.path == "/api/v1/contractors" and request.method == "POST":
            body = json.loads(request.content)
            return httpx.Response(201, json={"id": 1001, "contractor_code": "CTR-1001", **body})
        if request.url.path == "/api/v1/contractors/1001" and request.method == "PATCH":
            return httpx.Response(200, json={"id": 1001, "status": "available"})
        if request.url.path == "/api/v1/contractors/1001" and request.method == "DELETE":
            return httpx.Response(204)
        return httpx.Response(404, json={"detail": "Not found"})

    client = CRMClient(base_url="http://crm.test:8000", transport=_mock_transport(handler))

    async def run_flow():
        h = await client.health()
        assert h["contractor_count"] == 1000

        lst = await client.list_contractors(q="Python", status="active", page=1, page_size=10)
        assert lst["total"] == 1000

        by_code = await client.get_contractor_by_code("ctr-0042")
        assert by_code["id"] == 42

        created = await client.create_contractor({"first_name": "Alex", "last_name": "Kim"})
        assert created["contractor_code"] == "CTR-1001"

        updated = await client.update_contractor(1001, {"status": "available", "notes": None})
        assert updated["status"] == "available"

        deleted = await client.delete_contractor(1001)
        assert deleted == {"deleted": True, "contractor_id": 1001}

    asyncio.run(run_flow())
    assert "q=Python" in captured[1][1]
    assert "status=active" in captured[1][1]
    assert captured[2][1].endswith("/api/v1/contractors/by-code/CTR-0042")


def test_crm_client_errors():
    def error_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/v1/contractors/9999":
            return httpx.Response(404, json={"detail": "Contractor with id 9999 not found."})
        raise httpx.ConnectError("Connection refused", request=request)

    client = CRMClient(base_url="http://crm.test:8000", transport=_mock_transport(error_handler))

    with pytest.raises(CRMAPIError, match="404"):
        asyncio.run(client.get_contractor_by_id(9999))

    with pytest.raises(CRMAPIError, match="at least one field"):
        asyncio.run(client.update_contractor(1, {"status": None}))

    with pytest.raises(CRMAPIError, match="Unable to reach"):
        asyncio.run(client.health())
