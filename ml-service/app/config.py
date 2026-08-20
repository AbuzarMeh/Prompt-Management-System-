import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """
    Central place to read and validate environment variables.
    Mirrors analytics-service/app/config.py's pattern exactly — same
    reasoning applies here: one source of truth instead of os.getenv()
    scattered across the codebase, secrets fail loudly, routing/non-secret
    values get sane defaults.
    """

    def __init__(self):
        self.ml_service_port: int = int(
            os.getenv("ML_SERVICE_PORT", "8003")
        )
        self.jwt_secret: str = self._require("JWT_SECRET")

        self.prompt_service_url: str = os.getenv(
            "PROMPT_SERVICE_URL", "http://localhost:8000"
        )
        self.review_service_url: str = os.getenv(
            "REVIEW_SERVICE_URL", "http://localhost:8001"
        )

        self.ml_service_username: str = self._require("ML_SERVICE_USERNAME")
        self.ml_service_password: str = self._require("ML_SERVICE_PASSWORD")

        self.huggingface_api_token: str = self._require("HUGGINGFACE_API_TOKEN")
        self.hf_embedding_model: str = os.getenv(
            "HF_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
        )
        self.hf_sentiment_model: str = os.getenv(
            "HF_SENTIMENT_MODEL", "cardiffnlp/twitter-roberta-base-sentiment-latest"
        )

        self.ml_refresh_interval_sec: int = int(
            os.getenv("ML_REFRESH_INTERVAL_SEC", "300")
        )
        self.sentiment_confidence_threshold: float = float(
            os.getenv("SENTIMENT_CONFIDENCE_THRESHOLD", "0.85")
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