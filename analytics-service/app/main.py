from fastapi import FastAPI

from app.config import settings

app = FastAPI(title="analytics-service")


@app.get("/health")
def health_check():
    """
    Unauthenticated health check, same spirit as the health checks
    already exposed on prompt-service and prompt-review-service.
    """
    return {"status": "UP"}