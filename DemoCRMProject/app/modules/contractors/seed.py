"""Deterministic dummy data seeder for 1000 contractor records."""

import random
from typing import List

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.contractors.models import Contractor

FIRST_NAMES = [
    "Aarav", "Elena", "Marcus", "Priya", "Liam", "Sofia", "Noah", "Maya", "Ethan", "Zara",
    "Daniel", "Ananya", "Lucas", "Hannah", "Omar", "Chloe", "Vikram", "Nadia", "Julian", "Kira",
    "Mateo", "Rohan", "Isla", "Gabriel", "Tessa", "Arjun", "Freya", "Caleb", "Meera", "Owen",
    "Leila", "Ryan", "Sienna", "Dev", "Amara", "Nathan", "Tara", "Leo", "Yuki", "Samir",
]

LAST_NAMES = [
    "Patel", "Rodriguez", "Chen", "Nair", "O'Connor", "Kim", "Sharma", "Bennett", "Alvarez", "Brooks",
    "Singh", "Kowalski", "Nguyen", "Foster", "Hassan", "Lindqvist", "Verma", "Diaz", "Morgan", "Sato",
    "Mehta", "Walker", "Fernandez", "Gupta", "Hayes", "Takahashi", "Murphy", "Rao", "Carter", "Silva",
    "Kulkarni", "Reed", "Morales", "Das", "Wright", "Park", "Menon", "Price", "Iyer", "Turner",
]

SPECIALTY_SKILLS = {
    "Backend Engineering": ["Python", "FastAPI", "PostgreSQL", "Docker", "Redis", "gRPC"],
    "Cloud Architecture": ["AWS", "Terraform", "Kubernetes", "IAM", "VPC", "Serverless"],
    "Frontend Engineering": ["TypeScript", "HTML5", "CSS3", "Web Components", "Accessibility", "Vite"],
    "Data Engineering": ["Spark", "Airflow", "dbt", "Snowflake", "Python", "Kafka"],
    "DevOps & SRE": ["Kubernetes", "GitHub Actions", "Prometheus", "Grafana", "Linux", "Terraform"],
    "Cybersecurity": ["SIEM", "SOC2", "Zero Trust", "PenTesting", "IAM", "Cloud Security"],
    "UI/UX Design": ["Figma", "Design Systems", "Prototyping", "User Research", "WCAG", "Wireframing"],
    "QA Automation": ["Playwright", "Pytest", "Selenium", "CI/CD", "Load Testing", "API Testing"],
    "AI & ML Engineering": ["PyTorch", "LLMs", "RAG", "MCP", "Vector DBs", "FastAPI"],
    "ERP & CRM Consulting": ["Salesforce", "SAP", "NetSuite", "HubSpot", "Data Migration", "SQL"],
}

LOCATIONS = [
    ("Austin, TX", "USA"),
    ("New York, NY", "USA"),
    ("Seattle, WA", "USA"),
    ("San Francisco, CA", "USA"),
    ("Chicago, IL", "USA"),
    ("Remote (US)", "USA"),
    ("Toronto, ON", "Canada"),
    ("Vancouver, BC", "Canada"),
    ("London, UK", "United Kingdom"),
    ("Berlin, Germany", "Germany"),
    ("Bengaluru, India", "India"),
    ("Hyderabad, India", "India"),
    ("Singapore", "Singapore"),
    ("Sydney, NSW", "Australia"),
]

STATUSES = ["active", "active", "active", "available", "available", "onboarding", "on_leave", "inactive"]
TAX_CLASSIFICATIONS = ["1099-NEC", "Corp-to-Corp", "W-2", "International"]
COMPANY_SUFFIXES = ["LLC", "Consulting", "Tech Partners", "Digital", "Systems", "Advisory", "Labs"]

NOTE_TEMPLATES = [
    "Strong delivery track record on enterprise API modernization.",
    "Available for full-time contract extensions next quarter.",
    "Preferred vendor for high-priority cloud migrations.",
    "Completed compliance & background verification.",
    "Experienced working across distributed US/EU engineering teams.",
    "Specialized in rapid prototyping and production hardening.",
]


def build_dummy_contractors(count: int = 1000, start_index: int = 1, seed: int = 42) -> List[Contractor]:
    """Generate deterministic, realistic Contractor ORM instances."""
    rng = random.Random(seed + start_index)
    specialties = list(SPECIALTY_SKILLS.keys())
    records: List[Contractor] = []

    for offset in range(count):
        seq = start_index + offset
        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        clean_first = "".join(ch for ch in first.lower() if ch.isalpha())
        clean_last = "".join(ch for ch in last.lower() if ch.isalpha())
        email = f"{clean_first}.{clean_last}.{seq}@contractors.demo"
        code = f"CTR-{seq:04d}"

        specialty = rng.choice(specialties)
        skill_pool = SPECIALTY_SKILLS[specialty]
        chosen_skills = rng.sample(skill_pool, k=min(4, len(skill_pool)))

        location, country = rng.choice(LOCATIONS)
        tax_class = "International" if country not in {"USA"} and rng.random() < 0.7 else rng.choice(TAX_CLASSIFICATIONS[:3])
        company_name = (
            f"{last.replace(chr(39), '')} {rng.choice(COMPANY_SUFFIXES)}"
            if tax_class == "Corp-to-Corp" or rng.random() < 0.45
            else None
        )

        area = rng.randint(210, 989)
        mid = rng.randint(200, 999)
        tail = rng.randint(1000, 9999)
        phone = f"+1-{area}-{mid}-{tail}"

        hourly_rate = round(rng.uniform(65.0, 210.0), 2)
        status = rng.choice(STATUSES)
        availability = rng.choice([20, 30, 35, 40, 40, 40])
        rating = round(rng.uniform(3.7, 5.0), 1)
        notes = rng.choice(NOTE_TEMPLATES)

        records.append(
            Contractor(
                contractor_code=code,
                first_name=first,
                last_name=last,
                email=email,
                phone=phone,
                company_name=company_name,
                specialty=specialty,
                skills=", ".join(chosen_skills),
                hourly_rate=hourly_rate,
                currency="USD",
                status=status,
                tax_classification=tax_class,
                location=location,
                country=country,
                availability_hours_per_week=availability,
                rating=rating,
                notes=notes,
            )
        )

    return records


def seed_contractors_if_empty(db: Session, target_count: int = 1000) -> int:
    """Seed dummy contractors only if the table currently has 0 rows."""
    existing_count = db.scalar(select(func.count(Contractor.id))) or 0
    if existing_count > 0:
        return 0

    records = build_dummy_contractors(count=target_count, start_index=1)
    db.add_all(records)
    db.commit()
    return len(records)
