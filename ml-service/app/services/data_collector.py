from app.config import settings
from app.services.auth_client import auth_client


class DataCollectionError(Exception):
    """
    Raised when a full page-walk fails partway through. Caught by the
    refresh job (Part 5), which keeps the last good in-memory state and
    logs what was skipped, rather than crashing the service.
    """
    pass


FETCH_PAGE_SIZE = 100


async def fetch_all_pages(base_url: str) -> list[dict]:
    """
    Same page-walking logic as analytics-service's fetch_all_pages —
    both services' PageResponse shape is identical
    (content/totalElements/totalPages/currentPage/pageSize) — kept as a
    separate copy here rather than importing across services, since
    ml-service must not depend on analytics-service's code per the
    architecture rule that every service gets its data over HTTP only.
    """
    all_items: list[dict] = []
    page = 0

    while True:
        url = f"{base_url}?page={page}&size={FETCH_PAGE_SIZE}"
        try:
            response = await auth_client.authenticated_request("GET", url)
            response.raise_for_status()
        except Exception as exc:
            raise DataCollectionError(
                f"Failed to fetch page {page} from {base_url}: {exc}"
            ) from exc

        data = response.json()
        content = data.get("content", [])
        all_items.extend(content)

        total_pages = data.get("totalPages", 1)
        current_page = data.get("currentPage", page)

        if not content or current_page >= total_pages - 1:
            break

        page += 1

    return all_items


async def fetch_prompts() -> list[dict]:
    return await fetch_all_pages(f"{settings.prompt_service_url}/api/prompts")


async def fetch_reviews() -> list[dict]:
    return await fetch_all_pages(f"{settings.review_service_url}/api/reviews")