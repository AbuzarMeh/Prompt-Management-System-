import logging

from app.services.data_collector import fetch_prompts, fetch_reviews, DataCollectionError
from app.services.hf_client import get_embedding, get_sentiment, HFRateLimitError, HFUnavailableError
from app.state.vector_store import vector_store
from app.state.review_store import review_store

logger = logging.getLogger(__name__)


async def refresh_embeddings():
    """
    Fetches current prompts, re-embeds only new/changed ones, prunes
    deleted ones. A prompt is considered changed if its updatedAt
    differs from what we embedded last time — cheap to compare, and
    updatedAt is guaranteed to change on any edit (Week 1 CRUD sets it).

    If HF becomes rate-limited or unreachable partway through, we stop
    calling it for the rest of *this* refresh cycle, but keep everything
    already embedded successfully — the next scheduled run picks up
    whatever was skipped, per Part 5's explicit requirement.
    """
    try:
        prompts = await fetch_prompts()
    except DataCollectionError as exc:
        logger.error("Embedding refresh: could not fetch prompts, skipping this cycle: %s", exc)
        return

    current_ids = {p["id"] for p in prompts}
    vector_store.prune_missing(current_ids)

    embedded, skipped_unchanged, skipped_error = 0, 0, 0

    for prompt in prompts:
        existing = vector_store.get(prompt["id"])
        if existing is not None and existing["embedded_updated_at"] == prompt["updatedAt"]:
            skipped_unchanged += 1
            continue

        try:
            vector = await get_embedding(prompt["content"])
            vector_store.set(prompt["id"], vector, prompt, prompt["updatedAt"])
            embedded += 1
        except HFRateLimitError:
            logger.warning(
                "Embedding refresh: rate limited, stopping this cycle. "
                "%d embedded, remaining prompts will be picked up next cycle.",
                embedded,
            )
            return
        except HFUnavailableError as exc:
            logger.error("Embedding refresh: failed for prompt %s, skipping: %s", prompt["id"], exc)
            skipped_error += 1

    logger.info(
        "Embedding refresh complete: %d embedded, %d unchanged (skipped), %d errored.",
        embedded, skipped_unchanged, skipped_error,
    )


async def refresh_review_sentiment():
    """
    Same incremental logic, applied to reviews. Change detection is by
    feedback text equality since reviews have no updatedAt (see
    ReviewStore's docstring). Reviews with empty feedback are skipped
    entirely, matching Part 4's "every review with non-empty feedback"
    requirement.
    """
    try:
        reviews = await fetch_reviews()
    except DataCollectionError as exc:
        logger.error("Review sentiment refresh: could not fetch reviews, skipping this cycle: %s", exc)
        return

    current_ids = {r["id"] for r in reviews}
    review_store.prune_missing(current_ids)

    scored, skipped_unchanged, skipped_empty, skipped_error = 0, 0, 0, 0

    for review in reviews:
        feedback = review.get("feedback", "").strip()
        if not feedback:
            skipped_empty += 1
            continue

        existing = review_store.get(review["id"])
        if existing is not None and existing["feedback_at_last_check"] == feedback:
            skipped_unchanged += 1
            continue

        try:
            label, confidence = await get_sentiment(feedback)
            review_store.set(review["id"], review, feedback, label, confidence)
            scored += 1
        except HFRateLimitError:
            logger.warning(
                "Review sentiment refresh: rate limited, stopping this cycle. "
                "%d scored, remaining reviews will be picked up next cycle.",
                scored,
            )
            return
        except HFUnavailableError as exc:
            logger.error("Review sentiment refresh: failed for review %s, skipping: %s", review["id"], exc)
            skipped_error += 1

    logger.info(
        "Review sentiment refresh complete: %d scored, %d unchanged (skipped), "
        "%d empty (skipped), %d errored.",
        scored, skipped_unchanged, skipped_empty, skipped_error,
    )


async def run_refresh_cycle():
    """
    Entry point called both at startup and on every scheduled interval.
    Embeddings and review sentiment are independent HF calls against
    independent stores, so one failing doesn't block the other.
    """
    await refresh_embeddings()
    await refresh_review_sentiment()