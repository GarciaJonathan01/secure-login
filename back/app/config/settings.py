"""
Login Seguro - Configuración de la aplicación
Módulo de configuración centralizada con variables de entorno
"""
import re
from typing import Literal
from urllib.parse import quote
from pydantic import Field, field_validator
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

    @field_validator("JWT_SECRET_KEY")
    @classmethod
    def validate_jwt_key(cls, value: str) -> str:
        if not re.fullmatch(r"[0-9a-fA-F]{64}", value) or len(set(value.lower())) < 8:
            raise ValueError("JWT_SECRET_KEY must be a random 32-byte value encoded as 64 hexadecimal characters.")
        return value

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
