from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.actor import Actor
from app.api.dependencies import DB, CurrentActor, require
from app.core.permissions import P
from app.modules.settings.models import FarmSettings
from app.modules.settings.schemas import SettingsOut, SettingsUpdate
from app.modules.settings.service import load_settings, update_settings

router = APIRouter(prefix="/settings", tags=["Sozlamalar"])


@router.get("", response_model=SettingsOut)
def get_settings(db: DB, _: CurrentActor) -> FarmSettings:
    return load_settings(db)


@router.put("", response_model=SettingsOut)
def put_settings(
    body: SettingsUpdate, db: DB, actor: Annotated[Actor, Depends(require(P.SETTINGS_MANAGE))]
) -> FarmSettings:
    return update_settings(db, actor, body)
