from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.schemas.error import ErrorResponse
from app.security.jwt_verifier import JWTAuthError
from app.services.auth_client import login_at_startup
from app.routers.health import router as health_router
from app.routers.search import router as search_router
from app.routers.review_quality import router as review_quality_router

import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Log in to prompt-service so auth_client has a token before any
    # ML routers (added in later commits) need to call it.
    await login_at_startup()
    yield


app = FastAPI(title="ml-service", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(search_router)
app.include_router(review_quality_router)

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