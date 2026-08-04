import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """
    Central place to read and validate environment variables.
    Mirrors the *Properties.java pattern from prompt-review-service
    (AsyncExecutorProperties, JwtProperties) — one source of truth
    instead of os.getenv() scattered across the codebase.
    """

    def __init__(self):
        self.analytics_service_port: int = int(
            os.getenv("ANALYTICS_SERVICE_PORT", "8002")
        )


settings = Settings()