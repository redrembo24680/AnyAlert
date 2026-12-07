from datetime import datetime

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, require_admin
from app.models.governance import AuditLog
from app.models.user import User
from app.services import audit_service

router = APIRouter()


class AuditLogRead(BaseModel):
    id: int
    actor_id: int | None
    action: str
    resource: str
    result: str
    detail: str | None
    ip: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("/audit-logs", response_model=list[AuditLogRead])
async def list_audit_logs(
    request: Request,
    result: str | None = Query(None, pattern="^(allowed|denied)$"),
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Audit trail of data access. Admins only."""
    stmt = select(AuditLog).order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(limit)
    if result:
        stmt = stmt.where(AuditLog.result == result)
    rows = (await db.execute(stmt)).scalars().all()
    await audit_service.record(
        action="audit_log_read", resource="audit_logs",
        actor_id=admin.id, request=request,
    )
    return rows
