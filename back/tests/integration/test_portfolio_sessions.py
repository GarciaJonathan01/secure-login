"""Cookie, backup code and biometric regressions against isolated PostgreSQL."""
import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest

from app.application.use_cases.backup_code_service import BackupCodeService
from app.config.settings import get_settings
from app.domain.entities.user import UserRole
from app.infrastructure.database.biometric_cipher import decrypt_template
from app.infrastructure.database.user_repository_impl import UserRepositoryImpl
from app.main import app
from app.presentation.routes import face_routes
from app.presentation.middleware import session_cookie
from app.provision import provision

pytestmark = pytest.mark.skipif(
    os.getenv("LOGIN_PORTFOLIO_INTEGRATION") != "1", reason="requires isolated PostgreSQL",
)
ORIGIN = "http://localhost:3001"
PROFILE_PATH = "/api/auth/profile"
SEED_PASSWORD = "Disposable fictional fixture password"


@pytest.fixture
def account():
    settings = get_settings()
    assert settings.DATABASE_HOST == "127.0.0.1"
    assert settings.DATABASE_NAME == "login_portfolio_test"
    repo = UserRepositoryImpl()
    name = "portfolio-" + uuid4().hex[:12]
    user = provision(repo, UserRole.ADMIN, name, f"{name}@example.com", SEED_PASSWORD)
    try:
        yield repo, user
    finally:
        repo.delete(user.id)


def login(client, user):
    result = client.post("/api/auth/login", json={"username": user.username, "password": SEED_PASSWORD})
    assert result.status_code == 200
    assert "access_token" not in result.json()
    return result


def test_cookie_stage_logout_expiry_and_csrf(account, monkeypatch):
    repo, user = account
    with TestClient(app, headers={"Origin": ORIGIN}) as client:
        assert client.post("/api/auth/login", headers={"Origin": "https://example.invalid"},
                           json={"username": user.username, "password": SEED_PASSWORD}).status_code == 403
        initial = login(client, user)
        cookie_flags = initial.headers["set-cookie"].lower()
        assert "httponly" in cookie_flags and "samesite=strict" in cookie_flags
        assert "; secure" not in cookie_flags
        assert initial.headers["cache-control"] == "no-store"
        assert client.get("/api/admin/users").status_code == 403
        assert client.get(PROFILE_PATH).status_code == 403
        assert client.delete("/api/face/template").status_code == 403

        # Replace camera processing only. Persist a synthetic representation with the real repository.
        class SyntheticEnrollment:
            def __init__(self, user_repo, face_service):
                self.repo = user_repo

            def execute(self, user_id, request):
                return self.repo.update_face_encoding(user_id, "[0.125, 0.25]"), "Synthetic enrollment", {}

        monkeypatch.setattr(face_routes, "RegisterFaceUseCase", SyntheticEnrollment)
        face = client.post("/api/face/register", json={"image_data": "synthetic"})
        assert face.status_code == 200
        assert "access_token" not in (face.json().get("data") or {})
        assert client.get("/api/admin/users").status_code == 200
        assert client.get(PROFILE_PATH).status_code == 200
        raw = client.cookies.get(session_cookie.cookie_name())

        assert client.post("/api/auth/logout", headers={"Origin": "null"}).status_code == 403
        with TestClient(app) as missing_origin:
            missing_origin.cookies.set(session_cookie.cookie_name(), raw)
            assert missing_origin.post("/api/auth/logout").status_code == 403
        assert client.get("/api/admin/users").status_code == 200
        signed_out = client.post("/api/auth/logout")
        assert signed_out.status_code == 200
        assert "Max-Age=0" in signed_out.headers["set-cookie"]
        client.cookies.set(session_cookie.cookie_name(), raw)
        assert client.get("/api/admin/users").status_code == 403

        # Hold the database binding constant when testing signed-cookie expiration.
        import jwt
        from datetime import datetime, timedelta, timezone

        client.cookies.clear()
        login(client, user)
        assert client.get("/api/auth/session").status_code == 200
        latest = client.cookies.get(session_cookie.cookie_name())
        claims = jwt.decode(latest, get_settings().JWT_SECRET_KEY, algorithms=["HS256"])
        claims["exp"] = datetime.now(timezone.utc) - timedelta(seconds=1)
        expired = jwt.encode(claims, get_settings().JWT_SECRET_KEY, algorithm="HS256")
        client.cookies.clear()
        client.cookies.set(session_cookie.cookie_name(), expired)
        assert client.get("/api/auth/session").status_code == 403


def test_backup_expiry_rotation_limit_and_concurrent_consumption(account):
    repo, user = account
    assert repo.update_face_encoding(user.id, "[0.125, 0.25]")
    service = BackupCodeService(repo)
    old_code = service.generate_backup_code(user.id)
    new_code = service.generate_backup_code(user.id)
    assert old_code and new_code and old_code != new_code
    assert not service.verify_backup_code(user.id, old_code)
    assert service.invalidate_backup_code(user.id)
    assert not service.verify_backup_code(user.id, new_code)

    expiring = service.generate_backup_code(user.id)
    with repo._db.get_cursor() as cursor:
        cursor.execute("UPDATE users SET backup_code_expires_at = CURRENT_TIMESTAMP - INTERVAL '1 second' WHERE id = %s",
                       (user.id,))
    assert not service.verify_backup_code(user.id, expiring)

    limited = service.generate_backup_code(user.id)
    for _ in range(get_settings().BACKUP_CODE_MAX_ATTEMPTS):
        assert not service.verify_backup_code(user.id, "invalid")
    assert not service.is_available(user.id)
    assert not service.verify_backup_code(user.id, limited)

    race_code = service.generate_backup_code(user.id)
    with TestClient(app, headers={"Origin": ORIGIN}) as original:
        login(original, user)
        cookie = original.cookies.get(session_cookie.cookie_name())
    concurrent_start = Barrier(2)

    def redeem():
        with TestClient(app, headers={"Origin": ORIGIN}) as client:
            client.cookies.set(session_cookie.cookie_name(), cookie)
            concurrent_start.wait(timeout=5)
            return client.post("/api/face/backup-code/verify", json={"code": race_code}).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = sorted(pool.map(lambda _: redeem(), range(2)))
    assert outcomes == [200, 400]
    assert not service.is_available(user.id)


def test_encrypted_template_is_owner_bound_and_expires(account):
    repo, user = account
    clear = "[0.125, 0.25]"
    assert repo.update_face_encoding(user.id, clear)
    assert repo.find_by_id(user.id).face_encoding is None
    assert repo.find_by_id(user.id, include_biometrics=True).face_encoding == clear

    with repo._db.get_cursor() as cursor:
        cursor.execute("SELECT face_encoding FROM users WHERE id = %s", (user.id,))
        stored = cursor.fetchone()[0]
        assert stored != clear
        assert decrypt_template(user.id, stored) == clear
        assert decrypt_template(user.id + 1, stored) is None
        cursor.execute("SELECT COUNT(*) FROM audit_logs WHERE details LIKE %s", (f"%{clear}%",))
        assert cursor.fetchone()[0] == 0
        cursor.execute("UPDATE users SET face_template_expires_at = CURRENT_TIMESTAMP - INTERVAL '1 second' WHERE id = %s",
                       (user.id,))
    assert repo.find_by_id(user.id, include_biometrics=True).face_encoding is None
    assert repo.purge_expired_templates() >= 1

    with repo._db.get_cursor(commit=False) as cursor:
        cursor.execute("SELECT face_encoding FROM users WHERE id = %s", (user.id,))
        assert cursor.fetchone()[0] is None


def test_delete_template_revokes_sessions_and_backup_codes(account):
    repo, user = account
    assert repo.update_face_encoding(user.id, "[0.125, 0.25]")
    code = BackupCodeService(repo).generate_backup_code(user.id)
    with TestClient(app, headers={"Origin": ORIGIN}) as client:
        login(client, user)
        assert client.post("/api/face/backup-code/verify", json={"code": code}).status_code == 200
        assert client.delete("/api/face/template").status_code == 204
        assert client.get("/api/auth/session").status_code == 403
    assert not repo.find_by_id(user.id).face_registered
    assert not BackupCodeService(repo).is_available(user.id)
