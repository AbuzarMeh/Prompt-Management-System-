import logging
import pandas as pd

from app.config import settings
from app.services.auth_client import auth_client

logger = logging.getLogger(__name__)

# Larger than the services' own default page size (10) — since this is
# bulk collection for internal analytics, not a paginated UI list, fewer
# round trips is preferable. Still respects pagination rather than
# assuming everything fits on one page.
FETCH_PAGE_SIZE = 100


class DataCollectionError(Exception):
    """
    Raised when a full page-walk fails partway through (downstream
    unreachable, non-200 that isn't a 401, etc.). Caught by the
    scheduled refresh job (Part 5), which logs it and keeps serving
    the last successful snapshot rather than crashing — per the spec's
    explicit requirement in Part 3.
    """
    pass


async def fetch_all_pages(base_url: str) -> list[dict]:
    """
    Shared pagination walker for both /api/prompts and /api/reviews —
    both services use the identical PageResponse shape
    (content/totalElements/totalPages/currentPage/pageSize), so one
    function handles both rather than duplicating page-walking logic.

    Uses auth_client.authenticated_request so the shared token +
    retry-on-401 behavior applies automatically to every page fetched,
    not just the first.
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


async def fetch_prompts_dataframe() -> pd.DataFrame:
    """
    Fetches every prompt across all pages and loads them into a
    DataFrame with real datetime columns (not strings).
    """
    items = await fetch_all_pages(f"{settings.prompt_service_url}/api/prompts")
    df = pd.DataFrame(items)

    if not df.empty:
        df["createdAt"] = pd.to_datetime(df["createdAt"])
        df["updatedAt"] = pd.to_datetime(df["updatedAt"])

    return df


async def fetch_reviews_dataframe() -> pd.DataFrame:
    """
    Fetches every review across all pages and loads them into a
    DataFrame with a real datetime column.
    """
    items = await fetch_all_pages(f"{settings.review_service_url}/api/reviews")
    df = pd.DataFrame(items)

    if not df.empty:
        df["reviewedAt"] = pd.to_datetime(df["reviewedAt"])

    return df