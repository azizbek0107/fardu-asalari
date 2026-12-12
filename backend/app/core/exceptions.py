import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Expected business error; the message is shown to the end user (Uzbek)."""

    status_code = 400
    code = "bad_request"

    def __init__(
        self,
        message: str,
        *,
        code: str | None = None,
        details: Any = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code or self.code
        self.details = details
        self.headers = headers


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


class ConflictError(AppError):
    status_code = 409
    code = "conflict"


class RuleViolationError(AppError):
    status_code = 422
    code = "rule_violation"


class UnauthorizedError(AppError):
    status_code = 401
    code = "unauthorized"


class ForbiddenError(AppError):
    status_code = 403
    code = "forbidden"


class ServiceUnavailableError(AppError):
    status_code = 503
    code = "service_unavailable"


class TooManyRequestsError(AppError):
    status_code = 429
    code = "too_many_requests"


# Constraint name -> message, for races that slip past the service-level checks.
CONSTRAINT_MESSAGES = {
    "uq_customers_phone_live": "Bu telefon raqami bilan mijoz allaqachon mavjud",
    "uq_payments_idempotency_key": "Bu to'lov allaqachon qayd etilgan",
    "uq_sales_idempotency_key": "Bu sotuv allaqachon rasmiylashtirilgan",
    "uq_hives_code": "Bu raqamli uya mavjud",
    "uq_products_name": "Bu nomdagi mahsulot mavjud",
    "uq_users_username": "Bu login band",
    "uq_branches_name": "Bu nomdagi paseka mavjud",
    "uq_employees_user_id": "Bu foydalanuvchi boshqa xodimga biriktirilgan",
    "uq_inventory_items_sku": "Bu SKU band",
}


def _body(request: Request, code: str, message: str, details: Any = None) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details,
            "request_id": getattr(request.state, "request_id", None),
        }
    }


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            _body(request, exc.code, exc.message, exc.details), exc.status_code, headers=exc.headers
        )

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Rejected values are left out on purpose: they may contain passwords.
        details = [
            {"field": ".".join(str(p) for p in e["loc"][1:]), "message": e["msg"]} for e in exc.errors()
        ]
        return JSONResponse(
            _body(request, "validation_error", "Ma'lumotlar noto'g'ri kiritilgan", details), 422
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        message = {404: "Topilmadi", 405: "Metod qo'llab-quvvatlanmaydi"}.get(
            exc.status_code, str(exc.detail)
        )
        return JSONResponse(
            _body(request, f"http_{exc.status_code}", message), exc.status_code, headers=exc.headers
        )

    @app.exception_handler(IntegrityError)
    async def _integrity(request: Request, exc: IntegrityError) -> JSONResponse:
        name = getattr(getattr(exc.orig, "diag", None), "constraint_name", None) or ""
        if name not in CONSTRAINT_MESSAGES:
            logger.error("Unmapped integrity error", exc_info=exc, extra={"constraint": name})
        message = CONSTRAINT_MESSAGES.get(name, "Ma'lumotlar mavjud yozuvlarga zid")
        return JSONResponse(_body(request, "conflict", message, {"constraint": name}), 409)

    @app.exception_handler(OperationalError)
    async def _operational(request: Request, exc: OperationalError) -> JSONResponse:
        logger.error("Database unavailable or lock timeout", exc_info=exc)
        return JSONResponse(
            _body(request, "database_unavailable", "Baza vaqtincha band, qayta urinib ko'ring"), 503
        )

    @app.exception_handler(Exception)
    async def _unexpected(request: Request, exc: Exception) -> JSONResponse:
        # Runs outside RequestContextMiddleware, so the request id is passed explicitly.
        logger.error(
            "Unhandled error",
            exc_info=exc,
            extra={"request_id": getattr(request.state, "request_id", None)},
        )
        return JSONResponse(_body(request, "internal_error", "Serverda kutilmagan xatolik"), 500)
