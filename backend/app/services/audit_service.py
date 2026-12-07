"""Audit trail of data access.

Each record is written in its own short-lived DB session so that:
- an audit write never commits or rolls back the caller's transaction;
- a failure to write the audit record is logged but never breaks the request.
"""
import logging

from fastapi import Request

from app.db.session import SessionLocal
from app.models.governance import AuditLog

logger = logging.getLogger(__name__)

ALLOWED = "allowed"
DENIED = "denied"


def client_ip(request: Request | None) -> str | None:
    if request is None:
        return None
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()[:64]
    return request.client.host[:64] if request.client else None


async def record(
    *,
    action: str,
    resource: str,
    result: str = ALLOWED,
    actor_id: int | None = None,
    detail: str | None = None,
    request: Request | None = None,
) -> None:
    try:
        async with SessionLocal() as session:
            session.add(AuditLog(
                actor_id=actor_id,
                action=action[:50],
                resource=resource[:255],
                result=result,
                detail=detail[:500] if detail else None,
                ip=client_ip(request),
            ))
            await session.commit()
    except Exception:  # noqa: BLE001 - auditing must never break the request
        logger.exception("audit: failed to record %s %s (%s)", action, resource, result)
