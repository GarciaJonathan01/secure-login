"""
Login Seguro - Servicio de Auditoría
Registra todas las acciones del administrador con IP y ubicación
"""
import logging
from datetime import datetime
from typing import Optional, List
from dataclasses import dataclass
from fastapi import Request

from ..database.connection import get_db

logger = logging.getLogger(__name__)


@dataclass
class AuditLog:
    """Registro de auditoría"""
    id: Optional[int] = None
    action: str = ""
    admin_id: Optional[int] = None
    admin_username: str = ""
    target_user_id: Optional[int] = None
    target_username: str = ""
    details: str = ""
    ip_address: str = ""
    user_agent: str = ""
    location_country: str = ""
    location_city: str = ""
    location_region: str = ""
    created_at: Optional[datetime] = None


class AuditService:
    """Servicio para registrar y consultar auditoría"""
    
    def __init__(self):
        self._db = get_db()
    
    def get_real_ip(self, request: Request) -> str:
        """Use the peer reported by the server and avoid direct proxy-header trust."""
        return request.client.host if request.client else "unknown"

    async def log_action(
        self,
        request: Request,
        action: str,
        admin_id: int,
        admin_username: str,
        target_user_id: Optional[int] = None,
        target_username: str = "",
        details: str = ""
    ) -> bool:
        """Registra una acción de auditoría"""
        try:
            ip = self.get_real_ip(request)
            ip = self.get_real_ip(request)
            user_agent = request.headers.get("User-Agent", "")[:500]

            # Get Ecuador time (UTC-5)
            # Remove tzinfo to store as naive timestamp in DB (which reflects the local face value)
            from zoneinfo import ZoneInfo
            ec_time = datetime.now(ZoneInfo("America/Guayaquil")).replace(tzinfo=None)
            
            query = """
                INSERT INTO audit_logs 
                (action, admin_id, admin_username, target_user_id, target_username, 
                 details, ip_address, user_agent, location_country, location_city, location_region, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """
            
            with self._db.get_cursor() as cursor:
                cursor.execute(query, (
                    action,
                    admin_id,
                    admin_username,
                    target_user_id,
                    target_username,
                    details,
                    ip,
                    user_agent,
                    None,
                    None,
                    None,
                    ec_time
                ))
                result = cursor.fetchone()
                
                logger.info(f"Audit log: {action} by {admin_username} from {ip}")
                return result[0] if result else False
                
        except Exception as e:
            logger.error(f"Error registrando auditoría: {e}")
            return False
    
    async def log_failed_attempt(
        self,
        request: Request,
        username: str,
        reason: str,
        details: str = ""
    ) -> bool:
        """Registra un intento fallido (login, verificación facial, etc)"""
        try:
            ip = self.get_real_ip(request)
            try:
                user_agent = request.headers.get("User-Agent", "")[:500]
            except (ValueError, TypeError):
                user_agent = ""

            # Get Ecuador time (UTC-5)
            from zoneinfo import ZoneInfo
            ec_time = datetime.now(ZoneInfo("America/Guayaquil")).replace(tzinfo=None)
            
            query = """
                INSERT INTO audit_logs 
                (action, admin_username, target_username, details, ip_address, user_agent, 
                 location_country, location_city, location_region, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            with self._db.get_cursor() as cursor:
                cursor.execute(query, (
                    "failed_attempt",
                    "SYSTEM",  # Registrado por el sistema
                    username,
                    f"{reason} - {details}",
                    ip,
                    user_agent,
                    None,
                    None,
                    None,
                    ec_time
                ))
                return True
                
        except Exception as e:
            logger.error(f"Error registrando intento fallido: {e}")
            return False

    def get_logs(self, limit: int = 100, offset: int = 0) -> List[AuditLog]:
        """Obtiene los logs de auditoría"""
        query = """
            SELECT id, action, admin_id, admin_username, target_user_id, target_username,
                   details, ip_address, user_agent, location_country, location_city, 
                   location_region, created_at
            FROM audit_logs
            ORDER BY created_at DESC
            LIMIT %s OFFSET %s
        """
        
        try:
            with self._db.get_cursor(commit=False) as cursor:
                cursor.execute(query, (limit, offset))
                rows = cursor.fetchall()
                
                logs = []
                for row in rows:
                    logs.append(AuditLog(
                        id=row[0],
                        action=row[1],
                        admin_id=row[2],
                        admin_username=row[3] or "",
                        target_user_id=row[4],
                        target_username=row[5] or "",
                        details=row[6] or "",
                        ip_address=row[7] or "",
                        user_agent=row[8] or "",
                        location_country=row[9] or "",
                        location_city=row[10] or "",
                        location_region=row[11] or "",
                        created_at=row[12]
                    ))
                return logs
        except Exception as e:
            logger.error(f"Error obteniendo logs: {e}")
            return []
    
    def get_logs_count(self) -> int:
        """Cuenta total de logs"""
        query = "SELECT COUNT(*) FROM audit_logs"
        try:
            with self._db.get_cursor(commit=False) as cursor:
                cursor.execute(query)
                result = cursor.fetchone()
                return result[0] if result else 0
        except:
            return 0


# Singleton
_audit_service: Optional[AuditService] = None

def get_audit_service() -> AuditService:
    global _audit_service
    if _audit_service is None:
        _audit_service = AuditService()
    return _audit_service
