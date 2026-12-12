"""Local PostgreSQL integration coverage for privileged session transitions."""
import os
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest

from app.config.settings import get_settings
from app.domain.entities.user import UserRole
from app.infrastructure.database.user_repository_impl import UserRepositoryImpl
from app.main import app
from app.presentation.routes import face_routes
from app.provision import provision


@pytest.mark.skipif(os.getenv("LOGIN_PORTFOLIO_INTEGRATION") != "1", reason="requires isolated PostgreSQL")
def test_privileged_session_upgrade_and_logout(monkeypatch):
    settings = get_settings()
    assert settings.DATABASE_HOST == "127.0.0.1"
    assert settings.DATABASE_NAME == "login_portfolio_test"
    repo = UserRepositoryImpl()
    name = "portfolio-" + uuid4().hex[:12]
    password = "Disposably synthetic fixture password"
    user = provision(repo, UserRole.ADMIN, name, f"{name}@example.com", password)

    class SyntheticEnrollment:
        def __init__(self, user_repo, face_service):
            pass

        def execute(self, user_id, request):
            assert user_id == user.id
            return True, "Synthetic enrollment", {}

    monkeypatch.setattr(face_routes, "RegisterFaceUseCase", SyntheticEnrollment)
    try:
        with TestClient(app) as client:
            response = client.post("/api/auth/login", json={"username": name, "password": password})
            assert response.status_code == 200
            initial = {"Authorization": "Bearer " + response.json()["access_token"]}
            assert client.get("/api/admin/users", headers=initial).status_code == 403
            face = client.post("/api/face/register", headers=initial, json={"image_data": "synthetic"})
            assert face.status_code == 200
            verified = {"Authorization": "Bearer " + face.json()["data"]["access_token"]}
            assert client.get("/api/admin/users", headers=verified).status_code == 200
            assert client.post("/api/auth/logout", headers=verified).status_code == 200
            assert client.get("/api/admin/users", headers=verified).status_code == 403
            assert client.get("/api/face/status", headers=initial).status_code == 403
    finally:
        # The account is unique and lives only in the disposable database.
        repo.delete(user.id)
