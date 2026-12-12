from dataclasses import dataclass
from typing import Annotated, Any

from fastapi import Depends, Query
from sqlalchemy import Select, func
from sqlalchemy.orm import Session

MAX_PAGE_SIZE = 100


@dataclass(frozen=True)
class PageParams:
    page: int
    page_size: int


def page_params(
    page: Annotated[int, Query(ge=1, le=100_000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)] = 20,
) -> PageParams:
    return PageParams(page, page_size)


Paging = Annotated[PageParams, Depends(page_params)]


def paginate(db: Session, stmt: Select[Any], params: PageParams, *, scalars: bool = True) -> dict[str, Any]:
    # Counting keeps the filters but drops selected columns and eager joins, which dominate on big tables.
    # Not valid for grouped or DISTINCT statements.
    total = db.scalar(stmt.with_only_columns(func.count(), maintain_column_froms=True).order_by(None)) or 0
    paged = stmt.limit(params.page_size).offset((params.page - 1) * params.page_size)
    items = db.scalars(paged).unique().all() if scalars else db.execute(paged).all()
    return {"items": items, "total": total, "page": params.page, "page_size": params.page_size}
