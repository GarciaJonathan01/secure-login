"""Authenticated encryption of an account-bound biometric representation."""
import base64
from cryptography.fernet import Fernet, InvalidToken

from ...config.settings import get_settings


def _cipher() -> Fernet:
    key = bytes.fromhex(get_settings().BIOMETRIC_KEY)
    return Fernet(base64.urlsafe_b64encode(key))


def encrypt_template(user_id: int, template: str) -> str:
    return _cipher().encrypt(f"{user_id}:{template}".encode("utf-8")).decode("ascii")


def decrypt_template(user_id: int, encrypted: str | None) -> str | None:
    if not encrypted:
        return None
    try:
        plaintext = _cipher().decrypt(encrypted.encode("ascii")).decode("utf-8")
        owner, separator, template = plaintext.partition(":")
        return template if separator and owner == str(user_id) else None
    except (InvalidToken, UnicodeError):
        return None
