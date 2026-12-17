"""Application settings loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

INSECURE_DEFAULT_SECRET = "dev-only-insecure-secret-change-me-before-production"


class Settings(BaseSettings):
    """Centralized application configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "TollPlaza AI Traffic Analytics"
    app_env: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    # Security
    jwt_secret_key: str = INSECURE_DEFAULT_SECRET
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # Database
    database_url: str = "sqlite:///./data/toll_analytics.db"

    # CORS
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Upload & rate limits
    max_upload_size_mb: int = Field(default=25, ge=1, le=200)
    max_zip_files: int = Field(default=50, ge=1, le=500)
    max_zip_uncompressed_mb: int = Field(default=100, ge=1, le=1000)
    rate_limit_requests_per_minute: int = Field(default=120, ge=10, le=10000)
    upload_dir: Path = Path("./data/uploads")
    reports_dir: Path = Path("./data/reports")

    # ML / Inference
    yolo_weights_path: Path = Path("./weights/yolov8n.pt")
    ml_device: str = "cpu"
    detection_confidence_threshold: float = Field(default=0.45, ge=0.05, le=0.99)
    tracker_max_age: int = Field(default=30, ge=1, le=300)
    tracker_iou_threshold: float = Field(default=0.30, ge=0.05, le=0.95)
    mock_ml_inference: bool = False

    # Privacy & Optional License Plate Recognition (disabled by default)
    enable_lpr: bool = False
    lpr_lawful_basis: str = ""
    lpr_retention_hours: int = Field(default=24, ge=1, le=720)
    expose_lpr_in_reports: bool = False
    expose_lpr_in_logs: bool = False

    @field_validator("app_env")
    @classmethod
    def validate_env(cls, value: str) -> str:
        allowed = {"development", "test", "staging", "production"}
        normalized = value.lower().strip()
        if normalized not in allowed:
            raise ValueError(f"APP_ENV must be one of {sorted(allowed)}")
        return normalized

    @property
    def cors_origin_list(self) -> List[str]:
        origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        if self.app_env == "production" and "*" in origins:
            raise ValueError("Wildcard CORS origin '*' is not permitted in production")
        return origins

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def max_zip_uncompressed_bytes(self) -> int:
        return self.max_zip_uncompressed_mb * 1024 * 1024

    def validate_runtime_security(self) -> None:
        """Fail fast if insecure defaults are used in non-development environments."""
        if self.app_env in {"staging", "production"}:
            if (
                not self.jwt_secret_key
                or self.jwt_secret_key == INSECURE_DEFAULT_SECRET
                or len(self.jwt_secret_key) < 32
            ):
                raise RuntimeError(
                    "JWT_SECRET_KEY must be set to a strong random secret (>=32 chars) "
                    "in staging/production."
                )
        if self.enable_lpr and not self.lpr_lawful_basis.strip():
            raise RuntimeError(
                "ENABLE_LPR=true requires LPR_LAWFUL_BASIS to be documented."
            )

    def ensure_directories(self) -> None:
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        if self.database_url.startswith("sqlite:///"):
            db_path = Path(self.database_url.replace("sqlite:///", "", 1))
            if db_path.parent and str(db_path.parent) != ".":
                db_path.parent.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    settings = Settings()
    settings.ensure_directories()
    return settings
