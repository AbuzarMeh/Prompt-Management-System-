import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    def __init__(self):
        self.analytics_service_port: int = int(
            os.getenv("ANALYTICS_SERVICE_PORT", "8002")
        )
        self.jwt_secret: str = self._require("JWT_SECRET")

    @staticmethod
    def _require(key: str) -> str:
        value = os.getenv(key)
        if not value:
            raise RuntimeError(
                f"Missing required environment variable: {key}"
            )
        return value
settings = Settings()