"""Weekly time ranges shared by employee shifts."""

from collections.abc import Iterable
from datetime import time
from itertools import pairwise
from typing import Annotated, Self

from pydantic import Field, model_validator

from app.shared.types import ApiModel, InputModel

Weekday = Annotated[int, Field(ge=1, le=7)]


class WeeklyRangeOut(ApiModel):
    weekday: int
    start_time: time
    end_time: time


class WeeklyRangeIn(InputModel):
    weekday: Weekday
    start_time: time
    end_time: time

    @model_validator(mode="after")
    def _order(self) -> Self:
        if self.end_time <= self.start_time:
            raise ValueError("Tugash vaqti boshlanishdan keyin bo'lishi kerak")
        return self


def minutes(value: time) -> int:
    return value.hour * 60 + value.minute


def has_overlap(ranges: Iterable[tuple[int, int, int]]) -> bool:
    """`ranges` are (weekday, start minute, end minute)."""
    ordered = sorted(ranges)
    return any(a[0] == b[0] and b[1] < a[2] for a, b in pairwise(ordered))


def ensure_no_overlap(items: list[WeeklyRangeIn]) -> list[WeeklyRangeIn]:
    if has_overlap((i.weekday, minutes(i.start_time), minutes(i.end_time)) for i in items):
        raise ValueError("Vaqt oraliqlari bir-biriga to'g'ri kelib qolgan")
    return items
