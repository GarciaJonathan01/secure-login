from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import bcrypt
import jwt
import pytest
from fastapi import HTTPException

from app.config.settings import get_settings
from app.domain.entities.user import UserRole
from app.presentation.middleware.auth_middleware import (
    jwt_bearer, require_verified_session, verified_session,
)
from app.provision import provision


def test_provision_creates_privileged_user_with_bcrypt():
    repo = MagicMock()
    repo.find_by_email.return_value = None
    repo.find_by_username.return_value = None
    repo.create.side_effect = lambda user: user
    password = "test-only account credential"
    user = provision(repo, UserRole.ADMIN, "local-admin", "admin@example.com", password)
    assert user.role == UserRole.ADMIN
    assert not user.face_registered
    assert user.password_hash != password
    assert bcrypt.checkpw(password.encode(), user.password_hash.encode())
    repo.find_by_username.return_value = user
    with pytest.raises(ValueError):
        provision(repo, UserRole.ADMIN, "local-admin", "admin@example.com", password)


def test_privileged_session_requires_signed_completion_without_refreshing_lifetime():
    settings = get_settings()
    expiry = int((datetime.now(timezone.utc) + timedelta(minutes=3)).timestamp())
    pending = {"sub": "1", "exp": expiry}
    with pytest.raises(HTTPException) as denied:
        require_verified_session(pending)
    assert denied.value.status_code == 403
    response = verified_session(pending)
    claims = jwt_bearer.verify_jwt(response["access_token"])
    assert require_verified_session(claims)["exp"] == expiry
    raw = jwt.encode({"sub": "1"}, settings.JWT_SECRET_KEY, algorithm="HS256")
    assert jwt_bearer.verify_jwt(raw) is None
