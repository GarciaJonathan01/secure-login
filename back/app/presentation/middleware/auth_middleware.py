"""
Login Seguro - Middleware de Autenticación JWT
Valida tokens JWT y extrae información del usuario
"""
from typing import Optional
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from hmac import compare_digest
import logging
from starlette.concurrency import run_in_threadpool

from fastapi import Depends, Request, HTTPException, status
import jwt
from jwt import InvalidTokenError

from ...config.settings import get_settings
from ...infrastructure.database.user_repository_impl import get_user_repository

from .session_cookie import read_session_cookie

logger = logging.getLogger(__name__)


class JWTBearer:
    """Validate first-party cookie sessions against the current database binding."""

    def __init__(self, auto_error: bool = True):
        self.auto_error = auto_error
        self._settings = get_settings()

    async def __call__(self, request: Request) -> Optional[dict]:
        token = read_session_cookie(request)
        payload = self.verify_jwt(token) if token else None
        if payload and await run_in_threadpool(is_active_session, payload):
            return payload
        if self.auto_error:
            raise HTTPException(status_code=403, detail="Sesión inválida o expirada.")
        return None

    def verify_jwt(self, token: str) -> Optional[dict]:
        """Verifica y decodifica el token JWT"""
        try:
            payload = jwt.decode(
                token,
                self._settings.JWT_SECRET_KEY,
                algorithms=[self._settings.JWT_ALGORITHM],
                options={"require": ["sub", "exp"]},
            )
            
            # Verificar que tenga los campos necesarios
            if not payload.get("sub"):
                logger.warning("Token sin 'sub' claim")
                return None
            
            logger.info(f"Token decodificado exitosamente para user_id: {payload.get('sub')}")
            return payload
            
        except InvalidTokenError as e:
            logger.warning(f"Error verificando JWT: {e}")
            return None
        except Exception as e:
            logger.error(f"Error inesperado verificando JWT: {e}")
            return None


# Instancia global
jwt_bearer = JWTBearer()
optional_session = JWTBearer(auto_error=False)


def get_current_user_id(payload: dict) -> int:
    """Extrae el user_id del payload JWT"""
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Token inválido: falta user_id"
        )
    return int(user_id)


def require_verified_session(payload: dict = Depends(jwt_bearer)) -> dict:
    """Restrict sensitive routes to a session that completed a second factor."""
    if payload.get("second_factor") is not True:
        raise HTTPException(status_code=403, detail="Se requiere completar la verificación.")
    return payload


def verified_session(payload: dict) -> dict:
    """Upgrade the current session without extending its original lifetime."""
    settings = get_settings()
    expiry = min(
        datetime.fromtimestamp(payload["exp"], timezone.utc),
        datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    token = jwt.encode(
        {**payload, "exp": expiry, "second_factor": True},
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    return {
        "access_token": token,
        "expires_in": max(0, int((expiry - datetime.now(timezone.utc)).total_seconds())),
    }


def session_digest(payload: dict) -> str:
    session_id = payload.get("jti")
    if not isinstance(session_id, str) or not session_id or not session_id.isascii():
        raise HTTPException(status_code=403, detail="Sesión inválida")
    return sha256(session_id.encode("ascii")).hexdigest()


def is_active_session(payload: dict) -> bool:
    try:
        user_id = get_current_user_id(payload)
        digest = session_digest(payload)
    except (HTTPException, ValueError, TypeError):
        return False
    user = get_user_repository().find_by_id(user_id)
    if user is None or not compare_digest(user.active_session_token or "", digest):
        return False
    if payload.get("second_factor") is True:
        return user.face_registered and not user.requires_password_reset and not user.is_locked()
    return True
