import uuid
from collections.abc import Sequence
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query

from app.api.actor import Actor
from app.api.dependencies import DB, require
from app.core.permissions import P
from app.modules.users.models import Permission, Role, User
from app.modules.users.schemas import (
    PermissionOut,
    ResetTokenOut,
    RoleCreate,
    RoleOut,
    RoleUpdate,
    UserCreate,
    UserOut,
    UserUpdate,
)
from app.modules.users.service import UserService
from app.shared.pagination import Paging
from app.shared.types import Page

router = APIRouter(tags=["Foydalanuvchilar va rollar"])


def get_service(db: DB, actor: Annotated[Actor, Depends(require(P.USERS_MANAGE))]) -> UserService:
    return UserService(db, actor)


Service = Annotated[UserService, Depends(get_service)]


@router.get("/users", response_model=Page[UserOut])
def list_users(
    service: Service,
    paging: Paging,
    search: Annotated[str | None, Query(max_length=100)] = None,
    branch_id: uuid.UUID | None = None,
    is_active: bool | None = None,
) -> dict[str, Any]:
    return service.page(paging, search=search, branch_id=branch_id, is_active=is_active)


@router.post("/users", response_model=UserOut, status_code=201)
def create_user(body: UserCreate, service: Service) -> User:
    return service.create(body)


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(user_id: uuid.UUID, body: UserUpdate, service: Service) -> User:
    return service.update(user_id, body)


@router.post("/users/{user_id}/password-reset", response_model=ResetTokenOut, status_code=201)
def create_password_reset(user_id: uuid.UUID, service: Service) -> ResetTokenOut:
    return service.create_reset_token(user_id)


@router.get("/permissions", response_model=list[PermissionOut])
def list_permissions(service: Service) -> Sequence[Permission]:
    return service.list_permissions()


@router.get("/roles", response_model=list[RoleOut])
def list_roles(service: Service) -> Sequence[Role]:
    return service.list_roles()


@router.post("/roles", response_model=RoleOut, status_code=201)
def create_role(body: RoleCreate, service: Service) -> Role:
    return service.create_role(body)


@router.patch("/roles/{role_id}", response_model=RoleOut)
def update_role(role_id: uuid.UUID, body: RoleUpdate, service: Service) -> Role:
    return service.update_role(role_id, body)


@router.delete("/roles/{role_id}", status_code=204)
def delete_role(role_id: uuid.UUID, service: Service) -> None:
    service.delete_role(role_id)
