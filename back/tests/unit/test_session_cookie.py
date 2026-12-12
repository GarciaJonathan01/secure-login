from types import SimpleNamespace

from fastapi import Response

from app.presentation.middleware import session_cookie


def test_https_uses_host_only_secure_cookie(monkeypatch):
    monkeypatch.setattr(session_cookie, "get_settings",
                        lambda: SimpleNamespace(FRONTEND_ORIGIN="https://example.invalid"))
    response = Response()
    session_cookie.set_session_cookie(response, "synthetic-fixture", 30)
    header = response.headers["set-cookie"].lower()
    assert header.startswith("__host-secure-login=")
    assert all(value in header for value in ("secure", "httponly", "samesite=strict", "path=/", "max-age=30"))
    assert "domain=" not in header
