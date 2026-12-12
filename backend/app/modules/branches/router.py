import uuid
from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.actor import Actor
from app.api.dependencies import DB, CurrentActor, require
from app.core.permissions import P
from app.modules.branches.models import Branch
from app.modules.branches.schemas import BranchCreate, BranchOut, BranchUpdate
from app.modules.branches.service import BranchService

router = APIRouter(prefix="/branches", tags=["Pasekalar"])
Manager = Annotated[Actor, Depends(require(P.BRANCHES_MANAGE))]


@router.get("", response_model=list[BranchOut])
def list_branches(db: DB, actor: CurrentActor, active_only: bool = False) -> Sequence[Branch]:
    return BranchService(db, actor).find_all(active_only=active_only)


@router.post("", response_model=BranchOut, status_code=201)
def create_branch(body: BranchCreate, db: DB, actor: Manager) -> Branch:
    return BranchService(db, actor).create(body)


@router.patch("/{branch_id}", response_model=BranchOut)
def update_branch(branch_id: uuid.UUID, body: BranchUpdate, db: DB, actor: Manager) -> Branch:
    return BranchService(db, actor).update(branch_id, body)
