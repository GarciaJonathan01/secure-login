"""
Login Seguro - Rutas de Biometría Facial
Endpoints para registro y verificación facial
"""
from fastapi import APIRouter, HTTPException, status, Depends, Request, Response
from slowapi import Limiter
from slowapi.util import get_remote_address
import logging
from starlette.concurrency import run_in_threadpool

from ...application.dto.user_dto import (
    FaceRegisterRequest,
    FaceVerifyRequest,
    MessageResponse
)
from ...application.use_cases import RegisterFaceUseCase, VerifyFaceUseCase
from ...infrastructure.database import UserRepositoryImpl, get_user_repository
from ...infrastructure.services import DeepFaceService
from ..middleware.auth_middleware import (
    get_current_user_id, jwt_bearer, require_verified_session, session_digest, verified_session,
)
from ...config.settings import get_settings
from ..middleware.session_cookie import clear_session_cookie, read_session_cookie, set_session_cookie

logger = logging.getLogger(__name__)

# Router
router = APIRouter(prefix="/api/face", tags=["Biometría Facial"])


def get_user_id_from_request(request: Request) -> str:
    token = read_session_cookie(request)
    payload = jwt_bearer.verify_jwt(token) if token else None
    return f"user_{payload['sub']}" if payload else get_remote_address(request)


def upgrade_session(response: Response, payload: dict) -> None:
    session = verified_session(payload)
    set_session_cookie(response, session["access_token"], session["expires_in"])


# Rate limiting por usuario (no por IP)
limiter = Limiter(key_func=get_user_id_from_request)


def get_user_repository():
    return UserRepositoryImpl()


def get_face_service():
    return DeepFaceService()


@router.post("/register", response_model=MessageResponse)
@limiter.limit("30/minute")  # Aumentado para debugging
async def register_face(
    request: Request,
    response: Response,
    data: FaceRegisterRequest,
    payload: dict = Depends(jwt_bearer),
    user_repo: UserRepositoryImpl = Depends(get_user_repository),
    face_service: DeepFaceService = Depends(get_face_service)
):
    """
    Registra el rostro del usuario autenticado.
    
    - Requiere token JWT válido
    - Verifica anti-spoofing antes de registrar
    - Solo permite un registro por usuario
    """
    user_id = get_current_user_id(payload)
    
    use_case = RegisterFaceUseCase(user_repo, face_service)
    success, message, details = await run_in_threadpool(use_case.execute, user_id, data)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message
        )
    
    upgrade_session(response, payload)
    return MessageResponse(success=True, message=message, data=details)


@router.post("/verify", response_model=MessageResponse)
@limiter.limit("5/minute")  # Máximo 5 verificaciones por minuto
async def verify_face(
    request: Request,
    response: Response,
    data: FaceVerifyRequest,
    payload: dict = Depends(jwt_bearer),
    user_repo: UserRepositoryImpl = Depends(get_user_repository),
    face_service: DeepFaceService = Depends(get_face_service)
):
    """
    Verifica el rostro del usuario para completar el login.
    
    - Requiere token JWT válido
    - Verifica anti-spoofing (detecta fotos/videos)
    - Compara con el encoding facial almacenado
    - SIEMPRE retorna 200 para evitar redirecciones en el frontend
    """
    user_id = get_current_user_id(payload)
    
    use_case = VerifyFaceUseCase(user_repo, face_service)
    success, message, details = await run_in_threadpool(use_case.execute, user_id, data)
    
    if success:
        upgrade_session(response, payload)
    return MessageResponse(
        success=success,
        message=message,
        data=details
    )


@router.get("/status")
async def face_status(
    payload: dict = Depends(jwt_bearer),
    user_repo: UserRepositoryImpl = Depends(get_user_repository)
):
    """
    Obtiene el estado del registro facial del usuario.
    Incluye intentos restantes para sincronizar frontend con backend.
    """
    user_id = get_current_user_id(payload)
    user = user_repo.find_by_id(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado"
        )
    
    # Calcular intentos restantes (máximo 3)
    max_attempts = get_settings().MAX_LOGIN_ATTEMPTS
    remaining_attempts = max(0, max_attempts - user.failed_login_attempts)
    
    return {
        "user_id": user_id,
        "face_registered": user.face_registered,
        "requires_registration": not user.face_registered,
        "has_backup_code": user.has_backup_code(),
        "role": user.role,
        "remaining_attempts": remaining_attempts,
        "is_locked": user.is_locked(),
        "failed_attempts": user.failed_login_attempts
    }


# ===== ENDPOINTS DE CÓDIGO DE RESPALDO (FALLBACK BIOMÉTRICO) =====

from ...application.use_cases.backup_code_service import get_backup_code_service, BackupCodeService
from pydantic import BaseModel, Field


class BackupCodeRequest(BaseModel):
    """Request para verificar código de respaldo"""
    code: str = Field(max_length=64)


class BackupCodeResponse(BaseModel):
    """Response con código de respaldo generado"""
    success: bool
    message: str
    backup_code: str | None = None


def get_backup_service():
    return get_backup_code_service()


@router.delete("/backup-code", status_code=204)
def revoke_backup_code(
    payload: dict = Depends(require_verified_session),
    backup_service: BackupCodeService = Depends(get_backup_service),
):
    backup_service.invalidate_backup_code(get_current_user_id(payload))


@router.delete("/template", status_code=204)
def delete_template(
    response: Response,
    payload: dict = Depends(require_verified_session),
    user_repo: UserRepositoryImpl = Depends(get_user_repository),
):
    erased = user_repo.delete_face_template(get_current_user_id(payload), session_digest(payload))
    if not erased:
        raise HTTPException(status_code=403, detail="Sesión inválida.")
    clear_session_cookie(response)


@router.post("/backup-code/generate", response_model=BackupCodeResponse)
@limiter.limit("3/hour")  # Máximo 3 generaciones por hora para seguridad
async def generate_backup_code(
    request: Request,
    payload: dict = Depends(require_verified_session),
    backup_service: BackupCodeService = Depends(get_backup_service)
):
    """
    Genera un nuevo código de respaldo para el usuario.
    
    - El código es de un solo uso
    - Solo se muestra una vez, debe guardarse de forma segura
    - Invalida cualquier código anterior
    """
    user_id = get_current_user_id(payload)
    
    code = await run_in_threadpool(backup_service.generate_backup_code, user_id)
    
    if not code:
        return BackupCodeResponse(
            success=False,
            message="No se pudo generar el código de respaldo"
        )
    
    return BackupCodeResponse(
        success=True,
        message="Código de respaldo generado. Guárdelo en un lugar seguro, solo se muestra una vez.",
        backup_code=code
    )


@router.post("/backup-code/verify", response_model=MessageResponse)
@limiter.limit("5/minute")
async def verify_backup_code(
    request: Request,
    response: Response,
    data: BackupCodeRequest,
    payload: dict = Depends(jwt_bearer),
    backup_service: BackupCodeService = Depends(get_backup_service),
):
    is_valid = await run_in_threadpool(
        backup_service.verify_backup_code, get_current_user_id(payload), data.code,
    )
    if not is_valid:
        raise HTTPException(status_code=400, detail="Código inválido o no disponible.")
    upgrade_session(response, payload)
    return MessageResponse(
        success=True, message="Código de respaldo verificado.",
        data={"verified": True, "role": payload.get("role")},
    )
