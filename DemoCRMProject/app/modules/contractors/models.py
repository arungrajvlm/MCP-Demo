"""SQLAlchemy ORM model for contractors."""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Contractor(Base):
    """Represents an independent contractor or vendor resource in the CRM."""

    __tablename__ = "contractors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    contractor_code: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    first_name: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    last_name: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    email: Mapped[str] = mapped_column(String(150), unique=True, index=True, nullable=False)
    phone: Mapped[str] = mapped_column(String(40), nullable=False)
    company_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    specialty: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    skills: Mapped[str] = mapped_column(String(300), nullable=False)
    hourly_rate: Mapped[float] = mapped_column(Float, index=True, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    status: Mapped[str] = mapped_column(String(30), index=True, default="active", nullable=False)
    tax_classification: Mapped[str] = mapped_column(String(30), index=True, default="1099-NEC", nullable=False)
    location: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    country: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
    availability_hours_per_week: Mapped[int] = mapped_column(Integer, default=40, nullable=False)
    rating: Mapped[float] = mapped_column(Float, default=4.5, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )
