"""Business logic and data-access helpers for contractors."""

import math
from typing import Dict, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session

from app.modules.contractors.models import Contractor
from app.modules.contractors.schemas import (
    ContractorCreate,
    ContractorStatsResponse,
    ContractorUpdate,
)

ALLOWED_SORT_FIELDS = {
    "id": Contractor.id,
    "contractor_code": Contractor.contractor_code,
    "first_name": Contractor.first_name,
    "last_name": Contractor.last_name,
    "specialty": Contractor.specialty,
    "hourly_rate": Contractor.hourly_rate,
    "status": Contractor.status,
    "rating": Contractor.rating,
    "created_at": Contractor.created_at,
}


def list_contractors(
    db: Session,
    *,
    q: Optional[str] = None,
    status_filter: Optional[str] = None,
    specialty: Optional[str] = None,
    country: Optional[str] = None,
    tax_classification: Optional[str] = None,
    min_rate: Optional[float] = None,
    max_rate: Optional[float] = None,
    sort_by: str = "id",
    sort_order: str = "asc",
    page: int = 1,
    page_size: int = 25,
) -> Tuple[list, int, int]:
    """Return filtered, sorted, paginated contractors with total count."""
    query = select(Contractor)

    if q:
        pattern = f"%{q.strip()}%"
        query = query.where(
            or_(
                Contractor.contractor_code.ilike(pattern),
                Contractor.first_name.ilike(pattern),
                Contractor.last_name.ilike(pattern),
                Contractor.email.ilike(pattern),
                Contractor.company_name.ilike(pattern),
                Contractor.specialty.ilike(pattern),
                Contractor.skills.ilike(pattern),
                Contractor.location.ilike(pattern),
            )
        )

    if status_filter:
        query = query.where(Contractor.status == status_filter)
    if specialty:
        query = query.where(Contractor.specialty == specialty)
    if country:
        query = query.where(Contractor.country == country)
    if tax_classification:
        query = query.where(Contractor.tax_classification == tax_classification)
    if min_rate is not None:
        query = query.where(Contractor.hourly_rate >= min_rate)
    if max_rate is not None:
        query = query.where(Contractor.hourly_rate <= max_rate)

    count_query = select(func.count()).select_from(query.subquery())
    total = db.scalar(count_query) or 0

    sort_col = ALLOWED_SORT_FIELDS.get(sort_by, Contractor.id)
    order_fn = desc if sort_order.lower() == "desc" else asc
    query = query.order_by(order_fn(sort_col), asc(Contractor.id))

    offset = (page - 1) * page_size
    items = list(db.scalars(query.offset(offset).limit(page_size)).all())
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1

    return items, total, total_pages


def get_contractor_by_id(db: Session, contractor_id: int) -> Contractor:
    contractor = db.get(Contractor, contractor_id)
    if not contractor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Contractor with id {contractor_id} not found.",
        )
    return contractor


def get_contractor_by_code(db: Session, contractor_code: str) -> Contractor:
    contractor = db.scalar(
        select(Contractor).where(Contractor.contractor_code == contractor_code.strip().upper())
    )
    if not contractor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Contractor with code '{contractor_code}' not found.",
        )
    return contractor


def _generate_next_code(db: Session) -> str:
    max_id = db.scalar(select(func.max(Contractor.id))) or 0
    candidate_num = max_id + 1
    while True:
        code = f"CTR-{candidate_num:04d}"
        exists = db.scalar(select(Contractor.id).where(Contractor.contractor_code == code))
        if not exists:
            return code
        candidate_num += 1


def create_contractor(db: Session, payload: ContractorCreate) -> Contractor:
    email_exists = db.scalar(select(Contractor.id).where(Contractor.email == payload.email))
    if email_exists:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A contractor with email '{payload.email}' already exists.",
        )

    code = payload.contractor_code.strip().upper() if payload.contractor_code else _generate_next_code(db)
    code_exists = db.scalar(select(Contractor.id).where(Contractor.contractor_code == code))
    if code_exists:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A contractor with code '{code}' already exists.",
        )

    data = payload.model_dump(exclude={"contractor_code"})
    data["status"] = payload.status.value
    data["tax_classification"] = payload.tax_classification.value
    data["currency"] = payload.currency.upper()

    contractor = Contractor(contractor_code=code, **data)
    db.add(contractor)
    db.commit()
    db.refresh(contractor)
    return contractor


def update_contractor(db: Session, contractor_id: int, payload: ContractorUpdate) -> Contractor:
    contractor = get_contractor_by_id(db, contractor_id)
    updates = payload.model_dump(exclude_unset=True)

    if "email" in updates and updates["email"] != contractor.email:
        email_exists = db.scalar(
            select(Contractor.id).where(Contractor.email == updates["email"], Contractor.id != contractor_id)
        )
        if email_exists:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"A contractor with email '{updates['email']}' already exists.",
            )

    if "status" in updates and updates["status"] is not None:
        updates["status"] = updates["status"].value
    if "tax_classification" in updates and updates["tax_classification"] is not None:
        updates["tax_classification"] = updates["tax_classification"].value
    if "currency" in updates and updates["currency"] is not None:
        updates["currency"] = updates["currency"].upper()

    for key, value in updates.items():
        setattr(contractor, key, value)

    db.commit()
    db.refresh(contractor)
    return contractor


def delete_contractor(db: Session, contractor_id: int) -> None:
    contractor = get_contractor_by_id(db, contractor_id)
    db.delete(contractor)
    db.commit()


def get_contractor_stats(db: Session) -> ContractorStatsResponse:
    total = db.scalar(select(func.count(Contractor.id))) or 0
    avg_rate = db.scalar(select(func.avg(Contractor.hourly_rate))) or 0.0
    avg_rating = db.scalar(select(func.avg(Contractor.rating))) or 0.0
    total_hours = db.scalar(select(func.sum(Contractor.availability_hours_per_week))) or 0

    by_status: Dict[str, int] = {
        row[0]: row[1]
        for row in db.execute(
            select(Contractor.status, func.count(Contractor.id)).group_by(Contractor.status)
        ).all()
    }
    by_specialty: Dict[str, int] = {
        row[0]: row[1]
        for row in db.execute(
            select(Contractor.specialty, func.count(Contractor.id))
            .group_by(Contractor.specialty)
            .order_by(desc(func.count(Contractor.id)))
        ).all()
    }
    by_country: Dict[str, int] = {
        row[0]: row[1]
        for row in db.execute(
            select(Contractor.country, func.count(Contractor.id))
            .group_by(Contractor.country)
            .order_by(desc(func.count(Contractor.id)))
        ).all()
    }

    return ContractorStatsResponse(
        total_contractors=total,
        average_hourly_rate=round(float(avg_rate), 2),
        average_rating=round(float(avg_rating), 2),
        total_weekly_capacity_hours=int(total_hours),
        by_status=by_status,
        by_specialty=by_specialty,
        by_country=by_country,
    )
