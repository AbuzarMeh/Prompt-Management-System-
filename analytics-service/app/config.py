import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """
    Central place to read and validate environment variables.
    Mirrors the *Properties.java pattern from prompt-review-service
    (AsyncExecutorProperties, JwtProperties) — one source of truth
    instead of os.getenv() scattered across the codebase.

    Convention: routing/non-secret values get sane defaults.
    Secrets and credentials fail loudly if missing (no silent
    fallback that could mask a real misconfiguration).
    """

    def __init__(self):
        self.analytics_service_port: int = int(
            os.getenv("ANALYTICS_SERVICE_PORT", "8002")
        )
        self.jwt_secret: str = self._require("JWT_SECRET")

        self.prompt_service_url: str = os.getenv(
            "PROMPT_SERVICE_URL", "http://localhost:8000"
        )
        self.review_service_url: str = os.getenv(
            "REVIEW_SERVICE_URL", "http://localhost:8001"
        )

        self.analytics_service_username: str = self._require(
            "ANALYTICS_SERVICE_USERNAME"
        )
        self.analytics_service_password: str = self._require(
            "ANALYTICS_SERVICE_PASSWORD"
        )

        self.analytics_refresh_interval_sec: int = int(
            os.getenv("ANALYTICS_REFRESH_INTERVAL_SEC", "300")
        )

        self.cors_allowed_origins: list[str] = [
            origin.strip()
            for origin in os.getenv(
                "CORS_ALLOWED_ORIGINS", "http://localhost:5173"
            ).split(",")
            if origin.strip()
        ]

    @staticmethod
    def _require(key: str) -> str:
        value = os.getenv(key)
        if not value:
            raise RuntimeError(
                f"Missing required environment variable: {key}"
            )
        return value


settings = Settings()