"""Data governance scenario tests: roles (RBAC), consent, data quality, audit log.

Runs against a throw-away SQLite database, independent of the configured DATABASE_URL:
the app's DB dependency and the audit service's session factory are swapped for a
test engine. Email/Telegram sending is replaced with counters.

Run:  pytest tests/test_governance.py -v   (needs the dev extras, incl. aiosqlite)
"""
import asyncio

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.models  # noqa: F401 - register all mappers
from app.api.deps import get_db
from app.api.v1.endpoints import webhooks
from app.core.security import create_access_token
from app.db.base import Base
from app.main import app
from app.models.governance import AuditLog
from app.models.user import User
from app.services import audit_service

API = "/api/v1"


@pytest.fixture(scope="module")
def env(tmp_path_factory):
    db_file = tmp_path_factory.mktemp("governance") / "test.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_file.as_posix()}")
    session_factory = async_sessionmaker(bind=engine, expire_on_commit=False, class_=AsyncSession)

    async def setup():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        async with session_factory() as s:
            s.add_all([
                User(email="user@example.com", hashed_password="x"),
                User(email="admin@example.com", hashed_password="x", role="admin"),
            ])
            await s.commit()

    asyncio.run(setup())

    async def override_get_db():
        async with session_factory() as session:
            yield session

    sent = {"email": 0, "telegram": 0}
    originals = (
        audit_service.SessionLocal,
        webhooks._schedule_notification_email,
        webhooks._schedule_notification_telegram,
    )
    audit_service.SessionLocal = session_factory
    webhooks._schedule_notification_email = lambda **kw: sent.__setitem__("email", sent["email"] + 1)
    webhooks._schedule_notification_telegram = lambda **kw: sent.__setitem__("telegram", sent["telegram"] + 1)
    app.dependency_overrides[get_db] = override_get_db

    client = TestClient(app)
    yield {
        "client": client,
        "sent": sent,
        "user": {"Authorization": "Bearer " + create_access_token("1")},
        "admin": {"Authorization": "Bearer " + create_access_token("2")},
        "audit": lambda: asyncio.run(_audit_rows(session_factory)),
    }

    app.dependency_overrides.pop(get_db, None)
    (audit_service.SessionLocal,
     webhooks._schedule_notification_email,
     webhooks._schedule_notification_telegram) = originals
    asyncio.run(engine.dispose())


async def _audit_rows(session_factory) -> set[tuple[str, str]]:
    async with session_factory() as s:
        rows = (await s.execute(select(AuditLog))).scalars().all()
        return {(r.action, r.result) for r in rows}


def _new_tracker(env, url: str, threshold: float = 1000) -> int:
    r = env["client"].post(f"{API}/trackers/", headers=env["user"], json={
        "url": url, "network": "rozetka", "trigger_type": "price_below", "trigger_value": threshold,
    })
    assert r.status_code == 200, r.text
    return r.json()["id"]


def _price(env, tracker_id: int, price):
    return env["client"].post(f"{API}/webhooks/{tracker_id}/rozetka", json={"last_price": price})


# --- Roles -----------------------------------------------------------------

def test_me_returns_role(env):
    r = env["client"].get(f"{API}/users/me", headers=env["user"])
    assert r.status_code == 200
    assert r.json()["role"] == "user"


def test_user_cannot_read_audit_log(env):  # TC-11
    r = env["client"].get(f"{API}/admin/audit-logs", headers=env["user"])
    assert r.status_code == 403
    assert ("admin_access", "denied") in env["audit"]()


# --- Trackers + audit ------------------------------------------------------

def test_create_and_list_trackers_are_audited(env):  # TC-03
    _new_tracker(env, "https://rozetka.com.ua/p-list")
    r = env["client"].get(f"{API}/trackers/", headers=env["user"])
    assert r.status_code == 200
    rows = env["audit"]()
    assert ("tracker_create", "allowed") in rows
    assert ("tracker_list", "allowed") in rows


def test_delete_foreign_tracker_is_denied_and_audited(env):  # TC-05
    r = env["client"].delete(f"{API}/trackers/9999", headers=env["user"])
    assert r.status_code == 404
    assert ("tracker_delete", "denied") in env["audit"]()


# --- Data quality ----------------------------------------------------------

@pytest.mark.parametrize("payload", [
    {"last_price": -5},
    {"last_price": 0},
    {"last_old_price": 0},
    {"last_price": 500, "last_discount_percent": 150},
    {"last_price": 500, "last_discount_percent": -1},
])
def test_invalid_parser_data_is_rejected(env, payload):  # TC-09
    tid = _new_tracker(env, f"https://rozetka.com.ua/p-dq-{abs(hash(str(payload)))}")
    r = env["client"].post(f"{API}/webhooks/{tid}/rozetka", json=payload)
    assert r.status_code == 422
    assert ("data_quality_reject", "denied") in env["audit"]()


def test_invalid_data_on_other_platform_is_rejected(env):
    tid = _new_tracker(env, "https://allo.ua/p-dq")
    r = env["client"].post(f"{API}/webhooks/{tid}/allo", json={"last_price": 0})
    assert r.status_code == 422


@pytest.mark.parametrize("payload", [
    {"last_price": 1500, "last_discount_percent": 10},
    {"last_price": None},  # parser could not extract the price
])
def test_valid_parser_data_is_accepted(env, payload):
    tid = _new_tracker(env, f"https://rozetka.com.ua/p-ok-{abs(hash(str(payload)))}")
    r = env["client"].post(f"{API}/webhooks/{tid}/rozetka", json=payload)
    assert r.status_code == 200, r.text


# --- Consent ---------------------------------------------------------------

def test_consents_default_to_granted(env):
    r = env["client"].get(f"{API}/users/me/consents", headers=env["user"])
    assert r.status_code == 200
    items = r.json()
    assert {i["purpose"] for i in items} == {"email_notifications", "telegram_notifications"}
    assert all(i["granted"] for i in items)


def test_unknown_consent_purpose_is_rejected(env):
    r = env["client"].put(f"{API}/users/me/consents", headers=env["user"],
                          json={"purpose": "marketing", "granted": False})
    assert r.status_code == 422


def test_notification_respects_consent(env):  # TC-07, TC-10 (email channel)
    client, sent = env["client"], env["sent"]

    # consent granted -> email is sent on price drop
    sent["email"] = 0
    tid = _new_tracker(env, "https://rozetka.com.ua/p-consent-1")
    _price(env, tid, 1500)
    _price(env, tid, 900)
    assert sent["email"] == 1

    # revoke -> no email, denial audited
    r = client.put(f"{API}/users/me/consents", headers=env["user"],
                   json={"purpose": "email_notifications", "granted": False})
    assert r.status_code == 200 and r.json()["granted"] is False
    sent["email"] = 0
    tid = _new_tracker(env, "https://rozetka.com.ua/p-consent-2")
    _price(env, tid, 1500)
    _price(env, tid, 800)
    assert sent["email"] == 0
    rows = env["audit"]()
    assert ("consent_revoke", "allowed") in rows
    assert ("notification_send", "denied") in rows

    # grant again -> email is sent again
    r = client.put(f"{API}/users/me/consents", headers=env["user"],
                   json={"purpose": "email_notifications", "granted": True})
    assert r.json()["granted"] is True
    sent["email"] = 0
    tid = _new_tracker(env, "https://rozetka.com.ua/p-consent-3")
    _price(env, tid, 1500)
    _price(env, tid, 700)
    assert sent["email"] == 1


# --- Admin audit log -------------------------------------------------------

def test_admin_reads_audit_log(env):  # TC-12
    r = env["client"].get(f"{API}/admin/audit-logs", headers=env["admin"])
    assert r.status_code == 200
    results = {row["result"] for row in r.json()}
    assert results == {"allowed", "denied"}

    r = env["client"].get(f"{API}/admin/audit-logs?result=denied", headers=env["admin"])
    assert r.status_code == 200
    assert r.json() and all(row["result"] == "denied" for row in r.json())
