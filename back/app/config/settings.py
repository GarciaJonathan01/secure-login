"""
Login Seguro - Configuración de la aplicación
Módulo de configuración centralizada con variables de entorno
"""
import re
from typing import Literal
from urllib.parse import quote, urlsplit
from pydantic import Field, field_validator, model_validator
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración de la aplicación usando Pydantic para validación"""
    
    # Database
    DATABASE_HOST: str = "localhost"
    DATABASE_PORT: int = 5432
    DATABASE_NAME: str = "login_seguro"
    DATABASE_USER: str = "admin"
    DATABASE_PASSWORD: str = Field(repr=False)
    
    # JWT Configuration
    JWT_SECRET_KEY: str = Field(repr=False)
    JWT_ALGORITHM: Literal["HS256"] = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, ge=1, le=60)
    
    # Security
    BCRYPT_ROUNDS: int = 12
    MAX_LOGIN_ATTEMPTS: int = 3
    LOCKOUT_DURATION_MINUTES: int = 15
    
    FRONTEND_ORIGIN: str = "http://localhost:3001"
    BIOMETRIC_KEY: str = Field(repr=False)
    BIOMETRIC_RETENTION_DAYS: int = Field(default=30, ge=1, le=365)
    BACKUP_CODE_TTL_DAYS: int = Field(default=30, ge=1, le=90)
    BACKUP_CODE_MAX_ATTEMPTS: int = Field(default=5, ge=1, le=10)

    # CORS
    CORS_ORIGINS: list = ["http://localhost:3001", "http://127.0.0.1:3001"]
    
    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 30
    
    # Face Recognition
    FACE_RECOGNITION_MODEL: str = "VGG-Face"
    FACE_DISTANCE_THRESHOLD: float = 0.6
    
    @property
    def database_url(self) -> str:
        """Construye la URL de conexión a PostgreSQL"""
        return (
            f"postgresql://{quote(self.DATABASE_USER, safe='')}:{quote(self.DATABASE_PASSWORD, safe='')}"
            f"@{self.DATABASE_HOST}:{self.DATABASE_PORT}/{quote(self.DATABASE_NAME, safe='')}"
        )
    
    model_config = SettingsConfigDict(
        env_file=".env", case_sensitive=True, hide_input_in_errors=True,
    )

    @field_validator("JWT_SECRET_KEY", "BIOMETRIC_KEY")
    @classmethod
    def validate_random_hex_key(cls, value: str) -> str:
        if not re.fullmatch(r"[0-9a-fA-F]{64}", value) or len(set(value.lower())) < 8:
            raise ValueError("The key must be a random 32-byte value encoded as 64 hexadecimal characters.")
        return value

    @model_validator(mode="after")
    def validate_security_settings(self):
        if self.JWT_SECRET_KEY.lower() == self.BIOMETRIC_KEY.lower():
            raise ValueError("Signing and biometric encryption require different keys.")
        origin = urlsplit(self.FRONTEND_ORIGIN)
        if (not origin.hostname or origin.username is not None or origin.path or origin.query
                or origin.fragment or "*" in self.FRONTEND_ORIGIN):
            raise ValueError("FRONTEND_ORIGIN must be one exact origin without a trailing slash.")
        if origin.scheme != "https" and not (
            origin.scheme == "http" and origin.hostname in {"localhost", "127.0.0.1", "::1"}
        ):
            raise ValueError("HTTP is limited to a loopback frontend.")
        return self

    @field_validator("DATABASE_PASSWORD")
    @classmethod
    def validate_db_password(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("DATABASE_PASSWORD must be set.")
        return value


@lru_cache()
def get_settings() -> Settings:
    """Obtiene la configuración cacheada (singleton)"""
    return Settings()
