"""Issue and verify single-use recovery codes without reversible storage."""
import re
import secrets

import bcrypt

from ...config.settings import get_settings
from ...infrastructure.database import UserRepositoryImpl


class BackupCodeService:
    def __init__(self, user_repository: UserRepositoryImpl):
        self._user_repo = user_repository
        self._settings = get_settings()

    def generate_backup_code(self, user_id: int) -> str | None:
        code = secrets.token_hex(16).upper()
        code_hash = bcrypt.hashpw(code.encode("ascii"), bcrypt.gensalt()).decode("ascii")
        if self._user_repo.replace_backup_code(user_id, code_hash, self._settings.BACKUP_CODE_TTL_DAYS):
            return code
        return None

    def is_available(self, user_id: int) -> bool:
        return self._user_repo.get_backup_code_hash(user_id, self._settings.BACKUP_CODE_MAX_ATTEMPTS) is not None

    def verify_backup_code(self, user_id: int, code: str) -> bool:
        limit = self._settings.BACKUP_CODE_MAX_ATTEMPTS
        current_hash = self._user_repo.get_backup_code_hash(user_id, limit)
        if not current_hash:
            return False
        if re.fullmatch(r"[a-fA-F0-9]{32}", code) and bcrypt.checkpw(
            code.upper().encode("ascii"), current_hash.encode("ascii"),
        ):
            return self._user_repo.consume_backup_code(user_id, current_hash, limit)
        self._user_repo.record_backup_failure(user_id, current_hash, limit)
        return False

    def invalidate_backup_code(self, user_id: int) -> bool:
        return self._user_repo.invalidate_backup_code(user_id)


def get_backup_code_service() -> BackupCodeService:
    return BackupCodeService(UserRepositoryImpl())
