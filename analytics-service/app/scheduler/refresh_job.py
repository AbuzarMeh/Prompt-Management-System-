import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config import settings
from app.services.data_collector import (
    fetch_prompts_dataframe,
    fetch_reviews_dataframe,
    DataCollectionError,
)
from app.state.snapshot import current_snapshot

logger = logging.getLogger(__name__)


async def refresh_analytics():
    """
    Fetches fresh DataFrames from both downstream services and updates
    the shared snapshot in place. If either fetch fails, logs the error
    and keeps serving the last successful snapshot — per the spec's
    explicit requirement: "do not crash the whole refresh, log the
    failure clearly, and keep serving the last successful snapshot
    if one exists."
    """
    logger.info("analytics-service: starting scheduled refresh.")

    try:
        prompts_df = await fetch_prompts_dataframe()
        reviews_df = await fetch_reviews_dataframe()
    except DataCollectionError as exc:
        logger.error(
            "analytics-service: refresh failed — keeping last successful snapshot. "
            "Reason: %s", exc
        )
        return

    # In-place update — all importers of current_snapshot see the new data
    # immediately, since they all hold a reference to the same object.
    current_snapshot.update(prompts_df, reviews_df)

    logger.info(
        "analytics-service: refresh complete — %d prompts, %d reviews loaded.",
        len(prompts_df),
        len(reviews_df),
    )


def create_scheduler() -> AsyncIOScheduler:
    """
    Builds and returns the APScheduler instance. Called from main.py's
    lifespan so the scheduler shares the same async event loop as FastAPI.
    """
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        refresh_analytics,
        trigger="interval",
        seconds=settings.analytics_refresh_interval_sec,
        id="analytics_refresh",
        replace_existing=True,
    )
    return scheduler