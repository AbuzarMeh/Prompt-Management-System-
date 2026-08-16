import base64
import jwt
from fastapi import Header, Request

from app.config import settings


class JWTAuthError(Exception):
    """
    Raised by the JWT verification dependency on any auth failure.
    Caught by an exception handler in main.py, which converts it into
    a flat ErrorResponse body matching the other three services' shape —
    not FastAPI's default {"detail": ...} wrapper.
    """
    def __init__(self, message: str):
        self.message = message


def _decode_secret(secret: str) -> bytes:
    """
    Same dual-decode logic as analytics-service: prompt-service's
    JwtService.java uses plain Decoders.BASE64, while prompt-review-service's
    JwtService.java falls back to BASE64URL if the secret contains '-' or '_'.
    Mirroring the more defensive version here so ml-service stays correct
    even if JWT_SECRET is ever rotated to a URL-safe base64 value.
    """
    if "-" in secret or "_" in secret:
        return base64.urlsafe_b64decode(secret)
    return base64.b64decode(secret)


async def verify_jwt(request: Request, authorization: str = Header(default=None)):
    """
    FastAPI dependency mirroring JwtAuthenticationFilter.java: checks the
    header is present and Bearer-prefixed, then verifies signature and
    expiry against the shared JWT_SECRET.
    """
    if authorization is None or not authorization.startswith("Bearer "):
        raise JWTAuthError("Missing or invalid Authorization header.")

    token = authorization[len("Bearer "):]
    key_bytes = _decode_secret(settings.jwt_secret)

    try:
        jwt.decode(token, key_bytes, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise JWTAuthError("Invalid or expired JWT.")