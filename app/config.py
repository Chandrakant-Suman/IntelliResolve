import re
from pathlib import Path
from typing import Literal

from pydantic import Field, HttpUrl, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_ignore_empty=True,
        extra="ignore",
        hide_input_in_errors=True,
    )
    app_env: Literal["development", "test", "production"] = "development"
    database: Literal["sqlite", "mongo"] = "sqlite"
    sqlite_path: Path = Path("local.sqlite")
    database_name: str = Field("intelliresolve", pattern=r"^\w{1,60}$")
    mongodb_uri: SecretStr | None = None
    gemini_api_key: SecretStr | None = None
    groq_api_key: SecretStr | None = None
    gemini_model: str | None = None
    groq_model: str | None = None
    free_tier_confirmed: bool = False
    sandbox_github_token: SecretStr | None = None
    github_owner: Literal["Chandrakant-Suman"] = "Chandrakant-Suman"
    github_sandbox_repo: Literal["IntelliResolve-Sandbox"] = "IntelliResolve-Sandbox"
    jwt_secret: SecretStr | None = Field(None, min_length=32)
    log_level: Literal["INFO", "WARNING", "ERROR"] = "INFO"
    max_iterations: int = Field(6, ge=1, le=15)
    max_retries: int = Field(1, ge=0, le=3)
    llm_timeout: int = Field(15, ge=1, le=60)
    tool_timeout: int = Field(5, ge=1, le=30)
    max_patch_attempts: int = Field(3, ge=1, le=5)
    sandbox_mode: Literal["disabled", "fixture"] = "disabled"
    api_url: HttpUrl = HttpUrl("http://127.0.0.1:8000")
    evaluation_mode: Literal["offline", "live"] = "offline"
    daily_requests: int = Field(20, ge=0, le=100)

    @model_validator(mode="after")
    def validate_services(self):
        if self.database == "mongo" and (
            not self.mongodb_uri
            or not self.mongodb_uri.get_secret_value().startswith(
                ("mongodb://", "mongodb+srv://")
            )
        ):
            raise ValueError("Mongo requires MONGODB_URI")
        if self.app_env == "production" and not self.jwt_secret:
            raise ValueError("Set JWT_SECRET for production")
        for name in ("gemini", "groq"):
            key = getattr(self, name + "_api_key")
            model = getattr(self, name + "_model")
            segment = r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}"
            pattern = segment if name == "gemini" else rf"(?:{segment}/)?{segment}"
            if bool(key) != bool(model) or (model and not re.fullmatch(pattern, model)):
                raise ValueError(f"Configure both {name} API key and valid model ID")
        if self.evaluation_mode == "live" and not (
            self.free_tier_confirmed and (self.gemini_api_key or self.groq_api_key)
        ):
            raise ValueError("Live evaluation requires a confirmed free provider")
        return self
