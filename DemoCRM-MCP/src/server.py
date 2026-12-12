"""MCP server exposing Contractor CRM tools over stdio (local) or streamable-http (cloud)."""

import logging
import os
import sys
from typing import Any, Dict, Optional

from mcp.server.fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import JSONResponse

from src.client import CRMClient

# Keep stdout strictly reserved for MCP JSON-RPC frames in stdio mode.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stderr,
)
logger = logging.getLogger("contractor-crm-mcp")


def resolve_transport() -> str:
    """Use explicit MCP_TRANSPORT, or auto-select streamable-http when PORT is set (e.g. Render)."""
    explicit = os.getenv("MCP_TRANSPORT", "").strip().lower()
    if explicit:
        return explicit
    return "streamable-http" if os.getenv("PORT") else "stdio"


MCP_TRANSPORT = resolve_transport()
MCP_HOST = os.getenv("MCP_HOST", "0.0.0.0")
MCP_PORT = int(os.getenv("PORT", os.getenv("MCP_PORT", "8000")))
MCP_STATELESS_HTTP = os.getenv("MCP_STATELESS_HTTP", "true").lower() in {"1", "true", "yes"}

mcp = FastMCP(
    "contractor-crm",
    host=MCP_HOST,
    port=MCP_PORT,
    stateless_http=MCP_STATELESS_HTTP,
)
crm_client = CRMClient()


@mcp.custom_route("/", methods=["GET"])
async def root_info(_: Request) -> JSONResponse:
    """Root endpoint for quick verification on cloud hosts."""
    return JSONResponse(
        {
            "status": "ok",
            "service": "contractor-crm-mcp",
            "transport": MCP_TRANSPORT,
            "mcp_endpoint": "/mcp",
            "crm_api_url": crm_client.base_url,
        }
    )


@mcp.custom_route("/health", methods=["GET"])
async def health_route(_: Request) -> JSONResponse:
    """HTTP healthcheck endpoint for Render / load balancers."""
    return JSONResponse(
        {
            "status": "ok",
            "service": "contractor-crm-mcp",
            "transport": MCP_TRANSPORT,
            "mcp_endpoint": "/mcp",
        }
    )


@mcp.tool()
async def crm_health_check() -> Dict[str, Any]:
    """Check connectivity to the Contractor CRM API and report total contractor count."""
    return await crm_client.health()


@mcp.tool()
async def list_contractors(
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
    """Search, filter, sort, and paginate contractors in the CRM.

    Args:
        q: Free-text query matching code, name, email, company, skills, or location.
        status: Filter by status (active, available, onboarding, on_leave, inactive).
        specialty: Exact specialty filter (e.g., 'Cloud Architecture', 'Backend Engineering').
        country: Exact country filter (e.g., 'USA', 'Canada', 'India').
        tax_classification: One of 1099-NEC, Corp-to-Corp, W-2, International.
        min_rate: Minimum hourly rate filter.
        max_rate: Maximum hourly rate filter.
        sort_by: Sort field (id, contractor_code, first_name, last_name, specialty, hourly_rate, status, rating).
        sort_order: Either 'asc' or 'desc'.
        page: 1-based page number.
        page_size: Page size (1 to 200).
    """
    return await crm_client.list_contractors(
        q=q,
        status=status,
        specialty=specialty,
        country=country,
        tax_classification=tax_classification,
        min_rate=min_rate,
        max_rate=max_rate,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )


@mcp.tool()
async def get_contractor_stats() -> Dict[str, Any]:
    """Get aggregate Contractor CRM metrics by status, specialty, country, average rate, and capacity."""
    return await crm_client.get_contractor_stats()


@mcp.tool()
async def get_contractor_by_id(contractor_id: int) -> Dict[str, Any]:
    """Fetch a single contractor record by numeric database ID."""
    return await crm_client.get_contractor_by_id(contractor_id)


@mcp.tool()
async def get_contractor_by_code(contractor_code: str) -> Dict[str, Any]:
    """Fetch a single contractor record by contractor code (for example: CTR-0042)."""
    return await crm_client.get_contractor_by_code(contractor_code)


@mcp.tool()
async def create_contractor(
    first_name: str,
    last_name: str,
    email: str,
    phone: str,
    specialty: str,
    skills: str,
    hourly_rate: float,
    location: str,
    country: str = "USA",
    company_name: Optional[str] = None,
    currency: str = "USD",
    status: str = "active",
    tax_classification: str = "1099-NEC",
    availability_hours_per_week: int = 40,
    rating: float = 4.5,
    notes: Optional[str] = None,
    contractor_code: Optional[str] = None,
) -> Dict[str, Any]:
    """Create a new contractor in the CRM. Auto-generates contractor_code if omitted."""
    payload: Dict[str, Any] = {
        "first_name": first_name,
        "last_name": last_name,
        "email": email,
        "phone": phone,
        "company_name": company_name,
        "specialty": specialty,
        "skills": skills,
        "hourly_rate": hourly_rate,
        "currency": currency,
        "status": status,
        "tax_classification": tax_classification,
        "location": location,
        "country": country,
        "availability_hours_per_week": availability_hours_per_week,
        "rating": rating,
        "notes": notes,
    }
    if contractor_code is not None:
        payload["contractor_code"] = contractor_code
    return await crm_client.create_contractor(payload)


@mcp.tool()
async def update_contractor(
    contractor_id: int,
    first_name: Optional[str] = None,
    last_name: Optional[str] = None,
    email: Optional[str] = None,
    phone: Optional[str] = None,
    company_name: Optional[str] = None,
    specialty: Optional[str] = None,
    skills: Optional[str] = None,
    hourly_rate: Optional[float] = None,
    currency: Optional[str] = None,
    status: Optional[str] = None,
    tax_classification: Optional[str] = None,
    location: Optional[str] = None,
    country: Optional[str] = None,
    availability_hours_per_week: Optional[int] = None,
    rating: Optional[float] = None,
    notes: Optional[str] = None,
) -> Dict[str, Any]:
    """Partially update fields on an existing contractor record by numeric ID."""
    return await crm_client.update_contractor(
        contractor_id,
        {
            "first_name": first_name,
            "last_name": last_name,
            "email": email,
            "phone": phone,
            "company_name": company_name,
            "specialty": specialty,
            "skills": skills,
            "hourly_rate": hourly_rate,
            "currency": currency,
            "status": status,
            "tax_classification": tax_classification,
            "location": location,
            "country": country,
            "availability_hours_per_week": availability_hours_per_week,
            "rating": rating,
            "notes": notes,
        },
    )


@mcp.tool()
async def delete_contractor(contractor_id: int) -> Dict[str, Any]:
    """Delete a contractor record from the CRM by numeric ID."""
    return await crm_client.delete_contractor(contractor_id)


def main() -> None:
    logger.info(
        "Starting Contractor CRM MCP server (transport=%s, host=%s, port=%s, CRM_API_URL=%s)",
        MCP_TRANSPORT,
        MCP_HOST,
        MCP_PORT,
        crm_client.base_url,
    )
    if MCP_TRANSPORT not in {"stdio", "sse", "streamable-http"}:
        raise ValueError(f"Unsupported MCP_TRANSPORT: {MCP_TRANSPORT}")
    mcp.run(transport=MCP_TRANSPORT)  # type: ignore[arg-type]


if __name__ == "__main__":
    main()
