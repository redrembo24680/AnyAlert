"""Consent management.

Model: no row for (user, purpose) means consent is granted (opt-in at registration,
same behaviour as before this feature). A row with revoked_at set means the user
withdrew consent; granting again clears revoked_at.
"""
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.governance import CONSENT_PURPOSES, Consent


async def get_consents(db: AsyncSession, user_id: int) -> dict[str, Consent | None]:
    result = await db.execute(select(Consent).where(Consent.user_id == user_id))
    rows = {c.purpose: c for c in result.scalars().all()}
    return {p: rows.get(p) for p in CONSENT_PURPOSES}


def is_granted(row: Consent | None) -> bool:
    return row is None or row.revoked_at is None


async def has_consent(db: AsyncSession, user_id: int, purpose: str) -> bool:
    result = await db.execute(
        select(Consent).where(Consent.user_id == user_id, Consent.purpose == purpose)
    )
    return is_granted(result.scalars().first())


async def set_consent(db: AsyncSession, user_id: int, purpose: str, granted: bool) -> Consent:
    result = await db.execute(
        select(Consent).where(Consent.user_id == user_id, Consent.purpose == purpose)
    )
    row = result.scalars().first()
    now = datetime.now(timezone.utc)
    if row is None:
        row = Consent(user_id=user_id, purpose=purpose, granted_at=now)
        db.add(row)
    if granted:
        row.granted_at = now
        row.revoked_at = None
    else:
        row.revoked_at = now
    await db.commit()
    await db.refresh(row)
    return row
