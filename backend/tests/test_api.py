import hashlib
import hmac
import io
import json
import os
import secrets
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Force isolated test environment before importing app
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["APP_ENV"] = "test"
os.environ["JWT_SECRET_KEY"] = secrets.token_urlsafe(32)
os.environ["N8N_WEBHOOK_SECRET"] = "test-n8n-secret"
os.environ["SEED_ADMIN_EMAIL"] = "admin@aivoryx.ai"
os.environ["SEED_ADMIN_PASSWORD"] = "StrongAdminPass!2026"
os.environ["GEMINI_API_KEY"] = ""  # Explicitly unconfigured to test honest fallback

from app.core.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed_database  # noqa: E402

TEST_ENGINE = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=TEST_ENGINE)


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=TEST_ENGINE)
    Base.metadata.create_all(bind=TEST_ENGINE)
    db = TestingSessionLocal()
    seed_database(db)
    db.close()

    def override_get_db():
        s = TestingSessionLocal()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


def _login(client: TestClient, email: str, password: str) -> str:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def _headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_health_and_public_catalog(client: TestClient):
    h = client.get("/health")
    assert h.status_code == 200
    assert h.json()["database_connected"] is True

    assert client.get("/api/v1/public/pricing").status_code == 404
    services = client.get("/api/v1/public/services")
    assert services.status_code == 200
    assert len(services.json()) == 20
    assert all("starting_price_inr" not in item and "starting_price_usd" not in item for item in services.json())
    overview = client.get("/api/v1/public/overview")
    assert overview.json()["counts"]["services"] == 20
    blog = client.get("/api/v1/public/blog")
    assert blog.status_code == 200
    assert len(blog.json()) == 10
    assert len({post["slug"] for post in blog.json()}) == 10

    assert overview.status_code == 200


def test_auth_register_login_rbac_and_profile(client: TestClient):
    # Register client user
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Rohan Patel",
            "email": "rohan@company.in",
            "password": "ClientPassword!123",
            "company": "Patel Labs",
            "preferred_language": "gu",
            "preferred_currency": "INR",
        },
    )
    assert reg.status_code == 201
    client_token = reg.json()["access_token"]
    assert reg.json()["user"]["role"] == "client"

    # Client cannot access admin panel
    assert client.get("/api/v1/admin/analytics", headers=_headers(client_token)).status_code == 403

    # Update profile including encrypted tax_id
    upd = client.put(
        "/api/v1/auth/profile",
        headers=_headers(client_token),
        json={"tax_id": "24AAACP1234A1Z5", "preferred_language": "hi"},
    )
    assert upd.status_code == 200
    assert upd.json()["preferred_language"] == "hi"
    assert upd.json()["tax_id_masked"] == "****A1Z5"

    # Admin login & RBAC allowed
    admin_token = _login(client, "admin@aivoryx.ai", "StrongAdminPass!2026")
    analytics = client.get("/api/v1/admin/analytics", headers=_headers(admin_token))
    assert analytics.status_code == 200
    assert analytics.json()["users"]["clients"] == 1


def test_crm_lead_duplicate_detection_pipeline_and_csv(client: TestClient):
    # Public lead capture
    l1 = client.post(
        "/api/v1/public/contact",
        json={
            "name": "Meera Shah",
            "email": "meera@acme.in",
            "company": "Acme Corp",
            "phone": "+919900112233",
            "service_interest": "n8n Workflow Engineering",
            "budget_range": "2,50,000+",
            "marketing_consent": True,
        },
    )
    assert l1.status_code == 201
    assert l1.json()["duplicate_detected"] is False
    assert l1.json()["lead_score"] >= 60
    lead_id = l1.json()["id"]

    # Duplicate email flagged
    l2 = client.post("/api/v1/public/contact", json={"name": "Meera Duplicate", "email": "meera@acme.in"})
    assert l2.status_code == 201
    assert l2.json()["duplicate_detected"] is True

    admin_token = _login(client, "admin@aivoryx.ai", "StrongAdminPass!2026")

    # Move pipeline stage
    mv = client.patch(f"/api/v1/crm/leads/{lead_id}", headers=_headers(admin_token), json={"stage": "won", "estimated_value": 150000})
    assert mv.status_code == 200
    assert mv.json()["stage"] == "won"

    # Export CSV
    exp = client.get("/api/v1/crm/leads/export-csv", headers=_headers(admin_token))
    assert exp.status_code == 200
    assert "meera@acme.in" in exp.text

    # Import CSV
    csv_bytes = io.BytesIO(b"name,email,company,country\nJohn Doe,john@global.com,Global Inc,USA\n")
    imp = client.post(
        "/api/v1/crm/leads/import-csv",
        headers=_headers(admin_token),
        files={"file": ("leads.csv", csv_bytes, "text/csv")},
    )
    assert imp.status_code == 200
    assert imp.json()["imported"] == 1


def test_booking_slots_and_double_booking_prevention(client: TestClient):
    future_date = (datetime.now(timezone.utc) + timedelta(days=3)).date()
    while future_date.weekday() == 6:  # avoid default closed Sunday
        future_date += timedelta(days=1)

    slots_res = client.get(f"/api/v1/booking/slots?target_date={future_date.isoformat()}&duration=30&tz=Asia/Kolkata")
    assert slots_res.status_code == 200
    slots = slots_res.json()["slots"]
    assert len(slots) > 0

    chosen = slots[0]["start_time_utc"]
    b1 = client.post(
        "/api/v1/booking/appointments",
        json={
            "attendee_name": "Priya Nair",
            "attendee_email": "priya@startup.io",
            "duration_minutes": 30,
            "start_time_utc": chosen,
            "attendee_timezone": "Asia/Kolkata",
        },
    )
    assert b1.status_code == 201
    assert b1.json()["status"] == "confirmed"

    # Second booking for exact same slot MUST fail with 409 Conflict
    b2 = client.post(
        "/api/v1/booking/appointments",
        json={
            "attendee_name": "Overlap User",
            "attendee_email": "overlap@startup.io",
            "duration_minutes": 30,
            "start_time_utc": chosen,
            "attendee_timezone": "UTC",
        },
    )
    assert b2.status_code == 409


def test_ai_unconfigured_honesty_roi_and_ssrf_guard(client: TestClient):
    # Chatbot honestly reports unconfigured when GEMINI_API_KEY is empty
    chat = client.post("/api/v1/ai/chat", json={"message": "Hello AIVORYX", "language": "en", "session_key": "s1"})
    assert chat.status_code == 200
    assert chat.json()["configured"] is False
    assert chat.json()["reply"] is None
    conv_id = chat.json()["conversation_id"]

    # History & clear work
    hist = client.get("/api/v1/ai/history?session_key=s1")
    assert hist.status_code == 200
    assert len(hist.json()) == 1
    assert client.delete(f"/api/v1/ai/history/{conv_id}?session_key=s1").status_code == 200

    # Deterministic ROI Calculator works accurately
    roi = client.post(
        "/api/v1/ai/roi-calculator",
        json={
            "monthly_leads": 200,
            "avg_deal_value": 50000,
            "current_conversion_rate": 2.0,
            "hours_saved_per_week": 10,
            "hourly_cost": 1000,
            "projected_lift_percent": 25,
            "monthly_service_cost": 60000,
            "currency": "INR",
        },
    )
    assert roi.status_code == 200
    assert roi.json()["incremental_monthly_revenue"] == 50000.0
    assert roi.json()["net_monthly_gain"] > 0

    # SSRF guard blocks localhost audit
    audit_bad = client.post("/api/v1/ai/website-audit", json={"url": "http://127.0.0.1:8000"})
    assert audit_bad.status_code == 400


def test_invoices_discounts_manual_mark_paid_and_rbac(client: TestClient):
    admin_token = _login(client, "admin@aivoryx.ai", "StrongAdminPass!2026")
    reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Pay Client", "email": "pay@client.in", "password": "Password123!"},
    )
    client_token = reg.json()["access_token"]
    client_id = reg.json()["user"]["id"]

    # Discount code
    assert client.post(
        "/api/v1/payments/discounts",
        headers=_headers(admin_token),
        json={"code": "LAUNCH10", "discount_type": "percent", "discount_value": 10},
    ).status_code == 201

    inv = client.post(
        "/api/v1/payments/invoices",
        headers=_headers(admin_token),
        json={"client_id": client_id, "title": "Starter Retainer", "subtotal": 10000, "discount_code": "LAUNCH10", "tax_percent": 18, "currency": "INR"},
    )
    assert inv.status_code == 201
    assert inv.json()["discount_amount"] == 1000.0
    assert inv.json()["tax_amount"] == 1620.0
    assert inv.json()["total_amount"] == 10620.0
    invoice_id = inv.json()["id"]

    # Clients cannot record their own invoice as paid.
    denied = client.patch(
        f"/api/v1/payments/invoices/{invoice_id}/mark-paid",
        headers=_headers(client_token),
        json={"payment_method": "upi", "reference": "UPI-TEST-1"},
    )
    assert denied.status_code == 403

    marked = client.patch(
        f"/api/v1/payments/invoices/{invoice_id}/mark-paid",
        headers=_headers(admin_token),
        json={"payment_method": "upi", "reference": "UPI-TEST-1", "notes": "Verified in bank statement"},
    )
    assert marked.status_code == 200
    assert marked.json()["status"] == "paid"
    assert marked.json()["payment_id"] > 0


def test_automation_consent_and_n8n_hmac_callback(client: TestClient):
    admin_token = _login(client, "admin@aivoryx.ai", "StrongAdminPass!2026")
    center = client.get("/api/v1/automation/center", headers=_headers(admin_token))
    assert center.status_code == 200
    assert len(center.json()["workflows"]) == 12

    # Unsubscribe preference recorded
    unsub = client.post("/api/v1/public/consent/unsubscribe", json={"email": "optout@user.com", "unsubscribed_all": True})
    assert unsub.status_code == 200
    assert unsub.json()["unsubscribed_all"] is True

    # Invalid HMAC rejected
    assert client.post("/api/v1/automation/webhooks/n8n-callback", content=b'{"status":"success"}', headers={"X-AIVORYX-Signature": "sha256=invalid"}).status_code == 401

    # Valid HMAC accepted
    body = json.dumps({"status": "success"}).encode("utf-8")
    sig = hmac.new(b"test-n8n-secret", body, hashlib.sha256).hexdigest()
    ok = client.post("/api/v1/automation/webhooks/n8n-callback", content=body, headers={"X-AIVORYX-Signature": f"sha256={sig}"})
    assert ok.status_code == 200
    assert ok.json()["received"] is True
