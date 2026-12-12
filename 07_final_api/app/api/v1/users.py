from app.api.controllers import users as controller
from app.validation import Id
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.models.user import User
from app.schemas.user_create import UserCreate
from app.schemas.user_read import UserRead
from app.schemas.account_update import AccountUpdate
from app.security import hash_password, require_admin, require_staff
from app.rate_limit import RateLimitedRoute

router = APIRouter(route_class=RateLimitedRoute, prefix="/users", tags=["Учетные записи"])


@router.get("", response_model=list[UserRead], summary="Список учетных записей (администратор)")
async def users(user: User = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    return await controller.users(user, db)


@router.post(
    "", response_model=UserRead, status_code=201, summary="Создать студента или преподавателя"
)
async def create_user(
    data: UserCreate, user: User = Depends(require_staff), db: AsyncSession = Depends(get_db)
):
    return await controller.create_user(data, user, db)


@router.patch("/{user_id}", response_model=UserRead, summary="Редактировать учетную запись")
async def update_user(
    user_id: Id,
    data: AccountUpdate,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    return await controller.update_user(user_id, data, user, db)
