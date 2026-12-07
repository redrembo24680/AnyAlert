from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.governance import CONSENT_PURPOSES
from app.schemas.user import ConsentItem, ConsentUpdate, UserRead, UserUpdate
from app.services import audit_service, consent_service

router = APIRouter()

@router.get("/me", response_model=UserRead)
async def read_user_me(
    current_user: User = Depends(get_current_user),
):
    return current_user

@router.patch("/me", response_model=UserRead)
async def update_user_me(
    user_in: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if user_in.full_name is not None:
        current_user.full_name = user_in.full_name
    
    if user_in.email is not None:
        if user_in.email != current_user.email:
            stmt = select(User).where(User.email == user_in.email)
            result = await db.execute(stmt)
            if result.scalars().first():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Цей email вже використовується іншим користувачем",
                )
            current_user.email = user_in.email
            # У реальному проекті тут варто було б знову скинути is_email_verified і надіслати код
    
    db.add(current_user)
    await db.commit()
    await db.refresh(current_user)
    return current_user


@router.get("/me/consents", response_model=list[ConsentItem])
async def read_my_consents(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = await consent_service.get_consents(db, current_user.id)
    return [
        ConsentItem(
            purpose=purpose,
            granted=consent_service.is_granted(row),
            updated_at=(row.revoked_at or row.granted_at) if row else None,
        )
        for purpose, row in rows.items()
    ]


@router.put("/me/consents", response_model=ConsentItem)
async def update_my_consent(
    consent_in: ConsentUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if consent_in.purpose not in CONSENT_PURPOSES:
        raise HTTPException(
            status_code=422,
            detail=f"Невідома мета обробки даних: {consent_in.purpose}",
        )
    row = await consent_service.set_consent(
        db, current_user.id, consent_in.purpose, consent_in.granted)
    await audit_service.record(
        action="consent_grant" if consent_in.granted else "consent_revoke",
        resource=f"consents/{consent_in.purpose}",
        actor_id=current_user.id,
        request=request,
    )
    return ConsentItem(
        purpose=row.purpose,
        granted=consent_service.is_granted(row),
        updated_at=row.revoked_at or row.granted_at,
    )
