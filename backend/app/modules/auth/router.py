import logging
import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Cookie, Depends, Header, Response

from app.api.dependencies import DB, AnyActor, ClientIp, CurrentActor
from app.core.config import get_settings
from app.core.exceptions import ForbiddenError
from app.modules.auth.schemas import (
    AuthSessionOut,
    ChangePasswordIn,
    LoginIn,
    MeOut,
    PinIn,
    PinSetIn,
    ResetCodeConfirmIn,
    ResetCodeRequestIn,
    ResetCodeRequestOut,
    ResetConfirmIn,
    TokenOut,
)
from app.modules.auth.service import RESET_MESSAGE, AuthService, IssuedTokens, PendingEmail
from app.shared.email import send_email

router = APIRouter(prefix="/auth", tags=["Auth"])
logger = logging.getLogger(__name__)

COOKIE_NAME = "sz_refresh"
COOKIE_PATH = "/api/v1/auth"


def csrf_header(x_requested_with: Annotated[str | None, Header()] = None) -> None:
    """Cookie-authenticated endpoints need a header a cross-site form cannot set."""
    if x_requested_with != "XMLHttpRequest":
        raise ForbiddenError("CSRF header yo'q", code="csrf")


def get_service(db: DB) -> AuthService:
    return AuthService(db)


Service = Annotated[AuthService, Depends(get_service)]
RefreshCookie = Annotated[str | None, Cookie(alias=COOKIE_NAME)]


def _respond(response: Response, tokens: IssuedTokens) -> TokenOut:
    settings = get_settings()
    response.set_cookie(
        COOKIE_NAME,
        tokens.refresh_token,
        max_age=settings.refresh_token_days * 86400,
        path=COOKIE_PATH,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
    )
    return TokenOut(access_token=tokens.access_token, expires_in=tokens.expires_in)


@router.post("/login", response_model=TokenOut)
def login(
    body: LoginIn,
    response: Response,
    service: Service,
    ip: ClientIp,
    user_agent: Annotated[str | None, Header()] = None,
) -> TokenOut:
    return _respond(response, service.login(body.username, body.password, ip, user_agent))


@router.post("/refresh", response_model=TokenOut, dependencies=[Depends(csrf_header)])
def refresh(response: Response, service: Service, token: RefreshCookie = None) -> TokenOut:
    return _respond(response, service.refresh(token))


@router.post("/logout", status_code=204, dependencies=[Depends(csrf_header)])
def logout(response: Response, service: Service, token: RefreshCookie = None) -> None:
    service.logout(token)
    response.delete_cookie(COOKIE_NAME, path=COOKIE_PATH)


@router.get("/me", response_model=MeOut)
def me(actor: AnyActor, service: Service) -> MeOut:
    user = service.me(actor)
    return MeOut(
        id=user.id,
        username=user.username,
        full_name=user.full_name,
        branch_id=user.branch_id,
        must_change_password=user.must_change_password,
        has_pin=user.pin_hash is not None,
        roles=sorted(user.role_codes),
        permissions=sorted(user.permission_codes),
    )


@router.post("/change-password", status_code=204)
def change_password(body: ChangePasswordIn, actor: AnyActor, service: Service) -> None:
    service.change_password(actor, body.current_password, body.new_password)


@router.put("/pin", status_code=204)
def set_pin(body: PinSetIn, actor: CurrentActor, service: Service) -> None:
    """Sets the 4-digit PIN that unlocks the app; replacing an existing PIN needs the password."""
    service.set_pin(actor, body.pin, body.password)


@router.post("/pin/verify", status_code=204)
def verify_pin(body: PinIn, actor: CurrentActor, service: Service) -> None:
    service.verify_pin(actor, body.pin)


@router.post("/password-reset/confirm", status_code=204)
def confirm_password_reset(body: ResetConfirmIn, service: Service) -> None:
    service.confirm_reset(body.token, body.new_password)


@router.get("/sessions", response_model=list[AuthSessionOut])
def list_sessions(actor: CurrentActor, service: Service) -> list[AuthSessionOut]:
    return service.sessions(actor)


@router.delete("/sessions/{session_id}", status_code=204)
def revoke_session(session_id: uuid.UUID, actor: CurrentActor, service: Service) -> None:
    service.revoke_session(actor, session_id)


def _deliver(mail: PendingEmail) -> None:
    try:
        send_email(mail.to, mail.subject, mail.text)
    except Exception:
        # The response has already gone out; the user can ask for a new code.
        logger.exception("password reset email failed")


@router.post("/password-reset/request-code", response_model=ResetCodeRequestOut, status_code=202)
def request_reset_code(
    body: ResetCodeRequestIn, service: Service, ip: ClientIp, background: BackgroundTasks
) -> ResetCodeRequestOut:
    """Same answer whether or not the account exists; the email is sent after the response."""
    mail = service.request_reset_code(body.email, body.phone, ip)
    if mail is not None:
        background.add_task(_deliver, mail)
    return ResetCodeRequestOut(message=RESET_MESSAGE, expires_in_minutes=get_settings().reset_code_minutes)


@router.post("/password-reset/confirm-code", status_code=204)
def confirm_reset_code(body: ResetCodeConfirmIn, service: Service) -> None:
    service.confirm_reset_code(body.email, body.phone, body.code, body.new_password)
