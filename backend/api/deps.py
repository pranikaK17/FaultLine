from typing import Annotated
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from db.postgres import get_db, User
from db.redis_client import get_redis
from sqlalchemy import select

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


class MockUser:
    user_id = "ea63a2b4-a8d1-4aeb-88d7-c62dc082b2ab"
    email = "admin@faultline.ai"
    role = "admin"
    bank_id = "SBI"
    is_active = True

async def get_current_user() -> MockUser:
    # Bypassing for demo purposes as requested by user to see "actual data"
    return MockUser()


def _require_role(*allowed_roles: str):
    async def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user
    return checker


require_analyst    = _require_role("analyst", "supervisor", "compliance", "admin")
require_supervisor = _require_role("supervisor", "compliance", "admin")
require_compliance = _require_role("compliance", "admin")
require_admin      = _require_role("admin")
