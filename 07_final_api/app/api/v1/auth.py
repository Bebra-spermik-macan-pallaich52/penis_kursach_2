from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.controllers import auth
from app.db.session import get_db
from app.models.user import User
from app.rate_limit import RateLimitedRoute
from app.schemas.message_read import MessageRead
from app.schemas.password_change import PasswordChange
from app.schemas.profile_update import ProfileUpdate
from app.schemas.token_read import RefreshRequest, TokenRead
from app.schemas.user_read import UserRead
from app.security import get_current_user, optional_oauth2

router = APIRouter(route_class=RateLimitedRoute, tags=["Авторизация и профиль"])


@router.post("/auth/login", response_model=TokenRead, summary="Войти и получить пару токенов")
@router.post("/auth/token", response_model=TokenRead, summary="Получить пару JWT-токенов")
async def login(form: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    return await auth.login(form, db)


@router.post(
    "/auth/refresh", response_model=TokenRead, response_model_exclude_none=True,
    summary="Получить новый access-токен",
)
async def renew_token(
    data: RefreshRequest | None = None,
    access_token: str | None = Depends(optional_oauth2),
    db: AsyncSession = Depends(get_db),
):
    return await auth.renew_token(data, access_token, db)


@router.get("/users/me", response_model=UserRead, summary="Посмотреть свой профиль")
async def profile(user: User = Depends(get_current_user)):
    return user


@router.patch("/users/me", response_model=UserRead, summary="Изменить свой профиль")
async def update_profile(
    data: ProfileUpdate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db),
):
    return await auth.update_profile(data, user, db)


@router.put(
    "/users/me/password", response_model=MessageRead,
    summary="Сменить пароль и отозвать старые токены",
)
async def change_password(
    data: PasswordChange, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db),
):
    return await auth.change_password(data, user, db)


@router.delete("/auth/session", response_model=MessageRead, summary="Завершить все свои сеансы")
async def logout(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await auth.logout(user, db)
