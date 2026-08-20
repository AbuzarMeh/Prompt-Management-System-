import logging
import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class AuthClient:
    """
    Logs ml-service into prompt-service using its own dedicated machine
    credentials (ML_SERVICE_USERNAME/PASSWORD) — same pattern as
    analytics-service's AuthClient. Note: as of Week 4, prompt-service
    only recognizes a single hardcoded admin/admin123 account (see
    AuthenticationService.java), so ML_SERVICE_USERNAME/PASSWORD are
    currently set to those same shared credentials, not a distinct
    account prompt-service actually distinguishes. This is a known,
    documented simplification — see README — not a bug.

    One login is valid for calling both prompt-service and review-service,
    since both validate against the same shared JWT_SECRET.
    """

    def __init__(self):
        self._token: str | None = None

    async def login(self) -> str:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{settings.prompt_service_url}/api/auth/login",
                json={
                    "username": settings.ml_service_username,
                    "password": settings.ml_service_password,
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
        Shared entry point for every call ml-service makes to prompt-service
        or review-service. Attaches token; on 401, relogs in and retries once.
        """
        async with httpx.AsyncClient() as client:
            headers = kwargs.pop("headers", {})
            headers["Authorization"] = f"Bearer {self._token}"

            response = await client.request(method, url, headers=headers, **kwargs)

            if response.status_code == 401:
                logger.warning(
                    "ml-service: downstream call to %s returned 401, "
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
    Called from main.py's lifespan startup. Login failure is logged,
    not fatal — same resilience philosophy as analytics-service.
    """
    try:
        await auth_client.login()
        logger.info("ml-service: logged in to prompt-service successfully.")
    except httpx.HTTPStatusError as exc:
        logger.error(
            "ml-service: login to prompt-service failed with status %s. "
            "Service will start without a token; downstream calls will fail "
            "until a successful login occurs.",
            exc.response.status_code,
        )
    except httpx.RequestError as exc:
        logger.error(
            "ml-service: could not reach prompt-service at startup (%s). "
            "Service will start without a token.",
            exc,
        )