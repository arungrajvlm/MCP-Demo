"""Pydantic schemas for the Contractor CRM API."""

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class ContractorStatus(str, Enum):
    active = "active"
    available = "available"
    onboarding = "onboarding"
    on_leave = "on_leave"
    inactive = "inactive"


class TaxClassification(str, Enum):
    nec_1099 = "1099-NEC"
    corp_to_corp = "Corp-to-Corp"
    w2 = "W-2"
    international = "International"


class ContractorBase(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=80, description="Contractor's first name.")
    last_name: str = Field(..., min_length=1, max_length=80, description="Contractor's last name.")
    email: str = Field(..., min_length=5, max_length=150, description="Unique contact email address.")
    phone: str = Field(..., min_length=5, max_length=40, description="Contact phone number.")
    company_name: Optional[str] = Field(None, max_length=150, description="Optional LLC or vendor company name.")
    specialty: str = Field(..., min_length=2, max_length=100, description="Primary functional specialty.")
    skills: str = Field(..., min_length=2, max_length=300, description="Comma-separated list of skills.")
    hourly_rate: float = Field(..., gt=0, le=2000, description="Standard hourly billing rate.")
    currency: str = Field("USD", min_length=3, max_length=3, description="3-letter ISO currency code.")
    status: ContractorStatus = Field(ContractorStatus.active, description="Current engagement status.")
    tax_classification: TaxClassification = Field(
        TaxClassification.nec_1099, description="Tax/engagement classification."
    )
    location: str = Field(..., min_length=2, max_length=120, description="City/region or remote location.")
    country: str = Field(..., min_length=2, max_length=60, description="Country name.")
    availability_hours_per_week: int = Field(
        40, ge=1, le=80, description="Weekly available capacity in hours."
    )
    rating: float = Field(4.5, ge=1.0, le=5.0, description="Internal performance rating (1.0 - 5.0).")
    notes: Optional[str] = Field(None, max_length=2000, description="Optional recruiter/account notes.")


class ContractorCreate(ContractorBase):
    contractor_code: Optional[str] = Field(
        None,
        min_length=3,
        max_length=20,
        description="Optional unique contractor code (auto-generated if omitted).",
    )


class ContractorUpdate(BaseModel):
    first_name: Optional[str] = Field(None, min_length=1, max_length=80)
    last_name: Optional[str] = Field(None, min_length=1, max_length=80)
    email: Optional[str] = Field(None, min_length=5, max_length=150)
    phone: Optional[str] = Field(None, min_length=5, max_length=40)
    company_name: Optional[str] = Field(None, max_length=150)
    specialty: Optional[str] = Field(None, min_length=2, max_length=100)
    skills: Optional[str] = Field(None, min_length=2, max_length=300)
    hourly_rate: Optional[float] = Field(None, gt=0, le=2000)
    currency: Optional[str] = Field(None, min_length=3, max_length=3)
    status: Optional[ContractorStatus] = None
    tax_classification: Optional[TaxClassification] = None
    location: Optional[str] = Field(None, min_length=2, max_length=120)
    country: Optional[str] = Field(None, min_length=2, max_length=60)
    availability_hours_per_week: Optional[int] = Field(None, ge=1, le=80)
    rating: Optional[float] = Field(None, ge=1.0, le=5.0)
    notes: Optional[str] = Field(None, max_length=2000)


class ContractorResponse(ContractorBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    contractor_code: str
    status: str
    tax_classification: str
    created_at: datetime
    updated_at: datetime


class PaginatedContractorsResponse(BaseModel):
    items: List[ContractorResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class ContractorStatsResponse(BaseModel):
    total_contractors: int
    average_hourly_rate: float
    average_rating: float
    total_weekly_capacity_hours: int
    by_status: Dict[str, int]
    by_specialty: Dict[str, int]
    by_country: Dict[str, int]
