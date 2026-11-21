"""Modular environment configuration and logging setup for Sens Labs Inbound Engine."""

from __future__ import annotations

import logging
import os
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent

try:
    from pydantic_settings import BaseSettings as _PydanticBaseSettings
    from pydantic_settings import SettingsConfigDict

    _HAS_PYDANTIC_SETTINGS = True
except ImportError:  # pragma: no cover - fallback when pydantic-settings is absent
    _PydanticBaseSettings = BaseModel  # type: ignore[assignment,misc]
    SettingsConfigDict = None  # type: ignore[assignment,misc]
    _HAS_PYDANTIC_SETTINGS = False


load_dotenv(dotenv_path=BASE_DIR / ".env", override=False)


class Settings(_PydanticBaseSettings):  # type: ignore[misc]
    """Application settings bound strictly to environment variables."""

    if _HAS_PYDANTIC_SETTINGS:
        model_config = SettingsConfigDict(
            env_file=str(BASE_DIR / ".env"),
            env_file_encoding="utf-8",
            extra="ignore",
        )
    else:
        model_config = ConfigDict(extra="ignore")

    # Core
    ENV: str = "development"
    DEBUG: bool = True

    # Database Bridge (SSH Tunnel Read-Only)
    DB_HOST: str = "127.0.0.1"
    DB_PORT: int = 5432
    DB_USER: str = "postgres"
    DB_PASSWORD: str = "senha_do_banco_producao"
    DB_NAME: str = "senslabs_db"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "TROQUE_POR_SENHA_ALFANUMERICA"
    POSTGRES_DB: str = "senslabs_db"
    DATABASE_URL: str | None = None
    DB_CONNECT_TIMEOUT_SECONDS: int = 5

    # AI Copywriter (Gemini)
    GEMINI_API_KEY: str = "sua_chave_aqui"
    GEMINI_MODEL: str = "gemini-2.5-flash"
    AI_TIMEOUT_SECONDS: int = 30

    # Meta Graph API (Instagram)
    IG_ACCOUNT_ID: str = "id_da_conta_instagram"
    FB_PAGE_ACCESS_TOKEN: str = "token_de_longa_duracao"
    META_GRAPH_VERSION: str = "v20.0"
    PUBLIC_IMAGE_BASE_URL: str = "https://cdn.senslabs.com.br/inbound"
    META_API_TIMEOUT_SECONDS: int = 30

    # Business Rules & Rendering
    POSTS_PER_DAY: int = 2
    DEFAULT_HASHTAGS: str = "#SaaS #AutomacaoB2B #SensLabs"
    FEED_VIEWPORT_WIDTH: int = 1080
    FEED_VIEWPORT_HEIGHT: int = 1080
    STORY_VIEWPORT_WIDTH: int = 1080
    STORY_VIEWPORT_HEIGHT: int = 1920
    DEVICE_SCALE_FACTOR: int = 2
    OUTPUT_DIR: str = "assets/output"
    LOG_FILE: str = "logs/inbound_engine.log"

    @property
    def output_dir_path(self) -> Path:
        path = Path(self.OUTPUT_DIR)
        return path if path.is_absolute() else BASE_DIR / path

    @property
    def log_file_path(self) -> Path:
        path = Path(self.LOG_FILE)
        return path if path.is_absolute() else BASE_DIR / path


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance, reading os.environ when pydantic-settings is absent."""
    if _HAS_PYDANTIC_SETTINGS:
        return Settings()

    env_values: dict[str, Any] = {}
    for field_name in Settings.model_fields:
        if field_name in os.environ:
            env_values[field_name] = os.environ[field_name]
    return Settings(**env_values)


def setup_logger(name: str = "inbound_engine", settings: Settings | None = None) -> logging.Logger:
    """Configure structured logger outputting to stdout and LOG_FILE."""
    cfg = settings or get_settings()
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    level = logging.DEBUG if cfg.DEBUG else logging.INFO
    logger.setLevel(level)
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setLevel(level)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    log_path = cfg.log_file_path
    log_path.parent.mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    logger.propagate = False
    return logger
