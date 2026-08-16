from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def health_check():
    """
    Unauthenticated health check, same pattern analytics-service introduced.
    prompt-service and prompt-review-service still have no working health
    endpoint as of Week 3 — this is a new pattern, not matched against an
    existing one in the Java services.
    """
    return {"status": "UP"}