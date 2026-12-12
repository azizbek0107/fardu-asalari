import hashlib
import json
from typing import Any

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.actor import Actor
from app.core.exceptions import ConflictError


def fingerprint(operation: str, actor: Actor, body: BaseModel, **extra: Any) -> str:
    payload = {
        "op": operation,
        "user": str(actor.user_id),
        "body": body.model_dump(mode="json"),
        "extra": {k: str(v) for k, v in extra.items()},
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def claim(db: Session, key: str) -> None:
    """Serialize requests carrying the same key until the transaction ends."""
    db.execute(select(func.pg_advisory_xact_lock(func.hashtext("idem:" + key))))


def ensure_same_request(stored_hash: str | None, current_hash: str) -> None:
    if stored_hash != current_hash:
        raise ConflictError("Idempotency-Key boshqa so'rov uchun ishlatilgan", code="idempotency_key_reused")
