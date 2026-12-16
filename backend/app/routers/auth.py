# [OWNER: M3] Auth Router (T-M3-03)
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rate_limit import rate_limit_dependency
from app.db.session import get_db
from app.schemas.core_schemas import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
)
from app.services.auth_service import AuthService

router = APIRouter()
auth_service = AuthService()


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Dang ky tai khoan moi (bat buoc chap thuan Mien tru Y te)",
    dependencies=[Depends(rate_limit_dependency("auth_register", max_requests=10, window_seconds=60))],
)
async def register(
    payload: RegisterRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    return await auth_service.register_user(db, payload)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Dang nhap va nhan cap Access/Refresh JWT Token",
    dependencies=[Depends(rate_limit_dependency("auth_login", max_requests=15, window_seconds=60))],
)
async def login(
    payload: LoginRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    return await auth_service.authenticate_user(db, payload)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Cap moi Access Token va Refresh Token",
    dependencies=[Depends(rate_limit_dependency("auth_refresh", max_requests=30, window_seconds=60))],
)
async def refresh_token(
    payload: RefreshRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    return await auth_service.refresh_tokens(db, payload.refresh_token)
