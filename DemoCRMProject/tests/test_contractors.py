"""Automated tests for the Contractor CRM API and 1000-record seeder."""

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.modules.contractors.seed import seed_contractors_if_empty


def _make_test_client():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()
    try:
        seeded = seed_contractors_if_empty(db, target_count=1000)
        assert seeded == 1000
    finally:
        db.close()

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_seeded_1000_contractors_and_pagination():
    client = _make_test_client()
    try:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["contractor_count"] == 1000

        resp = client.get("/api/v1/contractors?page=1&page_size=25")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1000
        assert data["total_pages"] == 40
        assert len(data["items"]) == 25
        assert data["items"][0]["contractor_code"] == "CTR-0001"
    finally:
        app.dependency_overrides.clear()


def test_stats_and_filtering():
    client = _make_test_client()
    try:
        stats_resp = client.get("/api/v1/contractors/stats")
        assert stats_resp.status_code == 200
        stats = stats_resp.json()
        assert stats["total_contractors"] == 1000
        assert stats["average_hourly_rate"] > 0
        assert sum(stats["by_status"].values()) == 1000

        filtered = client.get("/api/v1/contractors?status=active&min_rate=100&page_size=10")
        assert filtered.status_code == 200
        for item in filtered.json()["items"]:
            assert item["status"] == "active"
            assert item["hourly_rate"] >= 100
    finally:
        app.dependency_overrides.clear()


def test_contractor_crud_and_by_code():
    client = _make_test_client()
    try:
        create_payload = {
            "first_name": "Jordan",
            "last_name": "Blake",
            "email": "jordan.blake@example.com",
            "phone": "+1-512-555-0144",
            "company_name": "Blake Cloud LLC",
            "specialty": "Cloud Architecture",
            "skills": "AWS, Terraform, Docker",
            "hourly_rate": 165.0,
            "currency": "USD",
            "status": "available",
            "tax_classification": "Corp-to-Corp",
            "location": "Austin, TX",
            "country": "USA",
            "availability_hours_per_week": 40,
            "rating": 4.9,
            "notes": "MCP test contractor",
        }
        created = client.post("/api/v1/contractors", json=create_payload)
        assert created.status_code == 201
        created_data = created.json()
        assert created_data["contractor_code"] == "CTR-1001"
        new_id = created_data["id"]

        by_code = client.get("/api/v1/contractors/by-code/CTR-1001")
        assert by_code.status_code == 200
        assert by_code.json()["email"] == "jordan.blake@example.com"

        patched = client.patch(
            f"/api/v1/contractors/{new_id}",
            json={"status": "active", "hourly_rate": 175.0},
        )
        assert patched.status_code == 200
        assert patched.json()["status"] == "active"
        assert patched.json()["hourly_rate"] == 175.0

        deleted = client.delete(f"/api/v1/contractors/{new_id}")
        assert deleted.status_code == 204

        missing = client.get(f"/api/v1/contractors/{new_id}")
        assert missing.status_code == 404
    finally:
        app.dependency_overrides.clear()


def test_frontend_served():
    client = _make_test_client()
    try:
        resp = client.get("/")
        assert resp.status_code == 200
        assert "Contractor CRM" in resp.text
    finally:
        app.dependency_overrides.clear()
