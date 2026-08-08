from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.schemas.error import ErrorResponse
from app.security.jwt_verifier import JWTAuthError, verify_jwt
from app.services.auth_client import login_at_startup, auth_client
from app.services.data_collector import fetch_prompts_dataframe, fetch_reviews_dataframe
from app.scheduler.refresh_job import create_scheduler, refresh_analytics
from app.routers.analytics import router as analytics_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 1. Log in to prompt-service so auth_client has a token
    await login_at_startup()

    # 2. Run an immediate first refresh so endpoints have data
    #    from the moment the service starts, not after the first
    #    scheduled interval fires (which could be 5 minutes away)
    await refresh_analytics()

    # 3. Start the background scheduler
    scheduler = create_scheduler()
    scheduler.start()

    yield

    # Shutdown
    scheduler.shutdown()


app = FastAPI(title="analytics-service", lifespan=lifespan)

# CORS — env-driven, comma-separated origins, matching the pattern
# already used in prompt-service and prompt-review-service's
# SecurityConfig.java CorsConfigurationSource beans.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
    expose a working health check endpoint. This is a new pattern
    introduced here, not something being matched against an existing one.
    Flagged for the mentor rather than presented as consistent with
    the other two services.
    """
    return {"status": "UP"}