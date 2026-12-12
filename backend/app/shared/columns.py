from enum import StrEnum

from sqlalchemy import Enum, Numeric


def str_enum(cls: type[StrEnum], name: str) -> Enum:
    """VARCHAR + CHECK instead of a native enum: adding a value stays a simple migration."""
    return Enum(cls, native_enum=False, create_constraint=True, length=24, name=name)


MONEY = Numeric(14, 2)
QUANTITY = Numeric(12, 3)
