from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, Request, Depends
from fastapi.responses import JSONResponse

from app.services.auth_client import login_at_startup, auth_client
from app.services.data_collector import fetch_prompts_dataframe, fetch_reviews_dataframe
from app.config import settings
from app.schemas.error import ErrorResponse
from app.security.jwt_verifier import JWTAuthError, verify_jwt
from app.routers.analytics import router as analytics_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await login_at_startup()
    yield
    # Shutdown — nothing to clean up yet


app = FastAPI(title="analytics-service", lifespan=lifespan)
app.include_router(analytics_router)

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


# TEMPORARY — throwaway debug route to confirm analytics-service's own
# login to prompt-service succeeded at startup. Remove once Part 3's
# data collection code actually exercises this token for real.
@app.get("/api/analytics/debug-token", dependencies=[Depends(verify_jwt)])
def debug_token():
    token = auth_client.get_token()
    return {"has_token": token is not None, "token_preview": token[:15] + "..." if token else None}

# TEMPORARY — throwaway debug route to confirm paginated data collection
# works end-to-end against both live services. Remove once Part 4's real
# endpoints exist and actually consume these DataFrames.
@app.get("/api/analytics/debug-collect", dependencies=[Depends(verify_jwt)])
async def debug_collect():
    prompts_df = await fetch_prompts_dataframe()
    reviews_df = await fetch_reviews_dataframe()

    return {
        "prompt_count": len(prompts_df),
        "review_count": len(reviews_df),
        "prompt_columns": list(prompts_df.columns) if not prompts_df.empty else [],
        "review_columns": list(reviews_df.columns) if not reviews_df.empty else [],
    }