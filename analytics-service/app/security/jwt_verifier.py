import base64
import jwt
from fastapi import Header, Request

from app.config import settings


class JWTAuthError(Exception):
    """
    Raised by the JWT verification dependency on any auth failure.
    Caught by an exception handler in main.py, which converts it into
    a flat ErrorResponse body matching prompt-service/prompt-review-service's
    JwtAuthenticationFilter.java shape — not FastAPI's default {"detail": ...} wrapper.
    """
    def __init__(self, message: str):
        self.message = message


def _decode_secret(secret: str) -> bytes:
    """
    prompt-service's JwtService.java treats JWT_SECRET as base64-encoded
    and decodes it before use as the HMAC signing key (Decoders.BASE64.decode(...)),
    not the raw string bytes. prompt-review-service's JwtService.java goes further
    and falls back to URL-safe base64 (BASE64URL) if the secret contains '-' or '_',
    since standard and URL-safe base64 alphabets differ on those two characters.
    Mirroring the more defensive version here so analytics-service stays correct
    even if the secret is later rotated to a value using the URL-safe alphabet.
    """
    if "-" in secret or "_" in secret:
        return base64.urlsafe_b64decode(secret)
    return base64.b64decode(secret)


async def verify_jwt(request: Request, authorization: str = Header(default=None)):
    """
    FastAPI dependency mirroring JwtAuthenticationFilter.java: checks the
    header is present and Bearer-prefixed, then actually verifies signature
    and expiry against the shared JWT_SECRET — not just "is a token present."
    """
    if authorization is None or not authorization.startswith("Bearer "):
        raise JWTAuthError("Missing or invalid Authorization header.")

    token = authorization[len("Bearer "):]
    key_bytes = _decode_secret(settings.jwt_secret)

    try:
        jwt.decode(token, key_bytes, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise JWTAuthError("Invalid or expired JWT.")