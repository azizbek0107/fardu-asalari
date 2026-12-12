from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.actor import Actor
from app.modules.audit import service as audit
from app.modules.settings.models import FarmSettings
from app.modules.settings.schemas import SettingsUpdate


def load_settings(db: Session) -> FarmSettings:
    """The row is created by `python -m app.cli seed`."""
    return db.scalars(select(FarmSettings)).one()


def update_settings(db: Session, actor: Actor, data: SettingsUpdate) -> FarmSettings:
    settings = load_settings(db)
    for key, value in data.model_dump().items():
        setattr(settings, key, value)
    changes = audit.diff(settings)
    if changes:
        audit.record(db, actor, "settings.updated", "settings", settings.id, changes)
    db.flush()
    return settings
