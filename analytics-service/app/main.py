from datetime import datetime

from fastapi import FastAPI, Request, Depends
from fastapi.responses import JSONResponse

from app.config import settings
from app.schemas.error import ErrorResponse
from app.security.jwt_verifier import JWTAuthError, verify_jwt

app = FastAPI(title="analytics-service")


@app.exception_handler(JWTAuthError)
async def jwt_auth_error_handler(request: Request, exc: JWTAuthError):
    error = ErrorResponse(
        timestamp=datetime.now(),
        status=401,
        error="Unauthorized",
        message=exc.message,
        path=request.url.path,
        validationErrors=None,
    )
    return JSONResponse(status_code=401, content=error.model_dump(mode="json"))


@app.get("/health")
def health_check():
    """
    Unauthenticated health check.

    Note: prompt-service and prompt-review-service do not currently
    expose a working health check endpoint (no /health route, and
    no spring-boot-starter-actuator dependency, so /actuator/health
    isn't available either). This is a new pattern introduced here,
    not something being matched against an existing one. Flagged for
    the mentor rather than presented as "consistent with the other
    two services."
    """
    return {"status": "UP"}

# TEMPORARY — throwaway route to verify JWT verification works end-to-end.
# Remove once a real protected endpoint exists (Part 4).
@app.get("/api/analytics/ping", dependencies=[Depends(verify_jwt)])
def ping():
    return {"pong": True}