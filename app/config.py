import os
from dataclasses import dataclass
from functools import lru_cache


def _as_bool(value: str, default: bool = False) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"} if value else default


@dataclass(frozen=True)
class Settings:
    database_url: str
    app_version: str
    enable_preview: bool
    db_expand_contract_compat: bool


@lru_cache
def get_settings() -> Settings:
    return Settings(
        database_url=os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg://lab:lab@localhost:5432/lab",
        ),
        app_version=os.getenv("APP_VERSION", "dev"),
        enable_preview=_as_bool(os.getenv("ENABLE_PREVIEW", "false")),
        db_expand_contract_compat=_as_bool(os.getenv("DB_EXPAND_CONTRACT_COMPAT", "false")),
    )
