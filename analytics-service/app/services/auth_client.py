import logging
import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class AuthClient:
    """
    Logs analytics-service into prompt-service using its own dedicated
    machine credentials (ANALYTICS_SERVICE_USERNAME/PASSWORD) — a separate
    concern from jwt_verifier.py, which checks tokens *presented to*
    analytics-service. This class obtains a token analytics-service
    presents to *others*.

    One login is valid for calling BOTH prompt-service and review-service,
    since both validate against the same shared JWT_SECRET (confirmed by
    the Week 3 spec: "Log in once ... using the same POST /api/auth/login
    endpoint" — singular login, reused for both downstream calls).
    """

    def __init__(self):
        self._token: str | None = None

    async def login(self) -> str:
        """
        Logs in and caches the token. Raises on failure — callers decide
        how to handle that (startup wraps this in try/except to log and
        continue rather than crash; authenticated_request relogs in on
        a downstream 401).
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{settings.prompt_service_url}/api/auth/login",
                json={
                    "username": settings.analytics_service_username,
                    "password": settings.analytics_service_password,
                },
            )
            response.raise_for_status()
            self._token = response.json()["token"]
            return self._token

    def get_token(self) -> str | None:
        return self._token

    async def authenticated_request(
        self, method: str, url: str, **kwargs
    ) -> httpx.Response:
        """
        Single shared entry point for every call analytics-service makes
        to prompt-service or review-service. Centralizes the "attach
        token, and if it comes back 401, relogin and retry exactly once"
        behavior the spec asks for, so callers (data_collector.py, etc.)
        don't each reimplement this by hand.

        Retries at most once, per spec: "treat that as a signal to log
        in again and retry once, rather than failing outright" — not
        an unbounded retry loop.
        """
        async with httpx.AsyncClient() as client:
            headers = kwargs.pop("headers", {})
            headers["Authorization"] = f"Bearer {self._token}"

            response = await client.request(method, url, headers=headers, **kwargs)

            if response.status_code == 401:
                logger.warning(
                    "analytics-service: downstream call to %s returned 401, "
                    "re-authenticating and retrying once.",
                    url,
                )
                await self.login()
                headers["Authorization"] = f"Bearer {self._token}"
                response = await client.request(method, url, headers=headers, **kwargs)

            return response


auth_client = AuthClient()


async def login_at_startup():
    """
    Called from main.py's lifespan startup. Login failure here (bad
    credentials, prompt-service unreachable) is logged, not fatal —
    same resilience philosophy the spec applies to refresh failures
    in Part 3 ("do not crash ... keep serving the last successful
    snapshot if one exists"). Applied one layer earlier: a failed
    startup login just means no token yet, not a dead service.
    """
    try:
        await auth_client.login()
        logger.info("analytics-service: logged in to prompt-service successfully.")
    except httpx.HTTPStatusError as exc:
        logger.error(
            "analytics-service: login to prompt-service failed with status %s. "
            "Service will start without a token; downstream calls will fail "
            "until a successful login occurs.",
            exc.response.status_code,
        )
    except httpx.RequestError as exc:
        logger.error(
            "analytics-service: could not reach prompt-service at startup (%s). "
            "Service will start without a token.",
            exc,
        )