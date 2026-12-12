"""Verify the service contract without printing test credentials."""
from unittest.mock import Mock

import bcrypt

from app.application.use_cases.backup_code_service import BackupCodeService
from app.config.settings import get_settings


def test_generation_persists_hash_only():
    repo = Mock()
    service = BackupCodeService(repo)
    code = service.generate_backup_code(1)
    user_id, digest, ttl = repo.replace_backup_code.call_args.args
    assert user_id == 1
    assert len(code) == 32
    assert digest != code
    assert bcrypt.checkpw(code.encode(), digest.encode())
    assert ttl == get_settings().BACKUP_CODE_TTL_DAYS


def test_acceptance_depends_on_atomic_repository_result():
    repo = Mock()
    service = BackupCodeService(repo)
    code = service.generate_backup_code(1)
    repo.get_backup_code_hash.return_value = repo.replace_backup_code.call_args.args[1]
    repo.consume_backup_code.side_effect = [True, False]
    assert service.verify_backup_code(1, code.lower())
    assert not service.verify_backup_code(1, code)
    assert repo.consume_backup_code.call_count == 2


def test_invalid_attempt_applies_only_to_observed_generation():
    repo = Mock()
    repo.get_backup_code_hash.return_value = "record"
    assert not BackupCodeService(repo).verify_backup_code(1, "malformed")
    repo.consume_backup_code.assert_not_called()
    repo.record_backup_failure.assert_called_once_with(1, "record", get_settings().BACKUP_CODE_MAX_ATTEMPTS)


def test_revocation_delegates_to_repository():
    repo = Mock()
    assert BackupCodeService(repo).invalidate_backup_code(1)
    repo.invalidate_backup_code.assert_called_once_with(1)
