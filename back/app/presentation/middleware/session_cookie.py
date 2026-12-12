"""HTTP boundary for the first-party session."""
from fastapi import Request, Response

from ...config.settings import get_settings


def cookie_name() -> str:
    enabled = get_settings().FRONTEND_ORIGIN.startswith("https://")
    return "__Host-secure-login" if enabled else "secure_login_session"


def read_session_cookie(request: Request) -> str | None:
    return request.cookies.get(cookie_name())


def set_session_cookie(response: Response, token: str, ttl: int) -> None:
    response.set_cookie(
        cookie_name(), token, max_age=ttl, path="/", httponly=True,
        secure=get_settings().FRONTEND_ORIGIN.startswith("https://"), samesite="strict",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        cookie_name(), path="/", httponly=True,
        secure=get_settings().FRONTEND_ORIGIN.startswith("https://"), samesite="strict",
    )
