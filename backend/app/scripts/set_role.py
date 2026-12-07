"""Assign a role to a user.

Usage (inside the backend container or venv):
    python -m app.scripts.set_role user@example.com admin
    python -m app.scripts.set_role user@example.com user
"""
import asyncio
import sys

from sqlalchemy import select

import app.models  # noqa: F401 - register all mappers
from app.db.session import SessionLocal
from app.models.user import User

ROLES = ("user", "admin")


async def main(email: str, role: str) -> int:
    if role not in ROLES:
        print(f"Unknown role '{role}'. Allowed: {', '.join(ROLES)}")
        return 1
    async with SessionLocal() as session:
        user = (await session.execute(select(User).where(User.email == email))).scalars().first()
        if not user:
            print(f"User {email} not found")
            return 1
        user.role = role
        await session.commit()
        print(f"{email}: role = {role}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    sys.exit(asyncio.run(main(sys.argv[1], sys.argv[2])))
