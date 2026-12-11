"""FastAPI router for the Contractor CRM module."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.contractors import service
from app.modules.contractors.schemas import (
    ContractorCreate,
    ContractorResponse,
    ContractorStatsResponse,
    ContractorStatus,
    ContractorUpdate,
    PaginatedContractorsResponse,
    TaxClassification,
)

router = APIRouter(prefix="/contractors", tags=["Contractors"])


@router.get(
    "",
    response_model=PaginatedContractorsResponse,
    operation_id="list_contractors",
    summary="List and search contractors",
    description=(
        "Retrieve a paginated list of contractors with optional full-text search across name, "
        "code, email, company, skills, and location, plus structured filters and sorting."
    ),
)
def list_contractors(
    q: Optional[str] = Query(None, description="Search query (name, code, email, company, skills, location)."),
    status: Optional[ContractorStatus] = Query(None, description="Filter by engagement status."),
    specialty: Optional[str] = Query(None, description="Filter by exact specialty name."),
    country: Optional[str] = Query(None, description="Filter by country name."),
    tax_classification: Optional[TaxClassification] = Query(None, description="Filter by tax classification."),
    min_rate: Optional[float] = Query(None, ge=0, description="Minimum hourly rate."),
    max_rate: Optional[float] = Query(None, ge=0, description="Maximum hourly rate."),
    sort_by: str = Query("id", description="Field to sort by (id, contractor_code, first_name, last_name, specialty, hourly_rate, status, rating, created_at)."),
    sort_order: str = Query("asc", pattern="^(asc|desc)$", description="Sort order: asc or desc."),
    page: int = Query(1, ge=1, description="Page number (1-indexed)."),
    page_size: int = Query(25, ge=1, le=200, description="Number of records per page (max 200)."),
    db: Session = Depends(get_db),
) -> PaginatedContractorsResponse:
    items, total, total_pages = service.list_contractors(
        db,
        q=q,
        status_filter=status.value if status else None,
        specialty=specialty,
        country=country,
        tax_classification=tax_classification.value if tax_classification else None,
        min_rate=min_rate,
        max_rate=max_rate,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )
    return PaginatedContractorsResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get(
    "/stats",
    response_model=ContractorStatsResponse,
    operation_id="get_contractor_stats",
    summary="Get contractor summary statistics",
    description="Return aggregate counts by status, specialty, and country, plus average rate and weekly capacity.",
)
def get_contractor_stats(db: Session = Depends(get_db)) -> ContractorStatsResponse:
    return service.get_contractor_stats(db)


@router.get(
    "/by-code/{contractor_code}",
    response_model=ContractorResponse,
    operation_id="get_contractor_by_code",
    summary="Get a contractor by contractor code",
    description="Look up a single contractor using their unique code such as CTR-0001.",
)
def get_contractor_by_code(contractor_code: str, db: Session = Depends(get_db)) -> ContractorResponse:
    return service.get_contractor_by_code(db, contractor_code)


@router.get(
    "/{contractor_id}",
    response_model=ContractorResponse,
    operation_id="get_contractor_by_id",
    summary="Get a contractor by numeric ID",
    description="Retrieve full details for a single contractor by database ID.",
)
def get_contractor(contractor_id: int, db: Session = Depends(get_db)) -> ContractorResponse:
    return service.get_contractor_by_id(db, contractor_id)


@router.post(
    "",
    response_model=ContractorResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="create_contractor",
    summary="Create a new contractor",
    description="Create a new contractor record. Auto-generates contractor_code if omitted.",
)
def create_contractor(payload: ContractorCreate, db: Session = Depends(get_db)) -> ContractorResponse:
    return service.create_contractor(db, payload)


@router.patch(
    "/{contractor_id}",
    response_model=ContractorResponse,
    operation_id="update_contractor",
    summary="Update an existing contractor",
    description="Partially update fields on an existing contractor record.",
)
def update_contractor(
    contractor_id: int,
    payload: ContractorUpdate,
    db: Session = Depends(get_db),
) -> ContractorResponse:
    return service.update_contractor(db, contractor_id, payload)


@router.delete(
    "/{contractor_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    operation_id="delete_contractor",
    summary="Delete a contractor",
    description="Permanently delete a contractor record by numeric ID.",
)
def delete_contractor(contractor_id: int, db: Session = Depends(get_db)) -> Response:
    service.delete_contractor(db, contractor_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
