"""FastAPI application entrypoint for the Contractor CRM."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import Base, SessionLocal, engine, get_db
from app.modules.contractors.models import Contractor
from app.modules.contractors.router import router as contractors_router
from app.modules.contractors.seed import seed_contractors_if_empty

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize database schema and seed 1000 dummy contractors on first boot."""
    Base.metadata.create_all(bind=engine)
    if settings.auto_seed:
        db = SessionLocal()
        try:
            seed_contractors_if_empty(db, target_count=settings.seed_count)
        finally:
            db.close()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Modular Contractor CRM API built with FastAPI. "
        "Currently implements the Contractors module (1000 seeded dummy records); "
        "structured for Contracts, Timesheets, Payroll, and future MCP server integration."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Active CRM modules
app.include_router(contractors_router, prefix=settings.api_prefix)

# Future modules will mount here:
# app.include_router(contracts_router, prefix=settings.api_prefix)
# app.include_router(timesheets_router, prefix=settings.api_prefix)
# app.include_router(payroll_router, prefix=settings.api_prefix)

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
def serve_frontend():
    """Serve the vanilla HTML/CSS/JS Contractor CRM dashboard."""
    index_path = STATIC_DIR / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {"message": f"{settings.app_name} is running. Visit /docs for Swagger UI."}


@app.get("/health", tags=["Health"], operation_id="health_check", summary="API health check")
def health_check(db: Session = Depends(get_db)):
    """Verify API and database connectivity and report current contractor count."""
    contractor_count = db.scalar(select(func.count(Contractor.id))) or 0
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.app_version,
        "modules": ["contractors"],
        "contractor_count": contractor_count,
    }
