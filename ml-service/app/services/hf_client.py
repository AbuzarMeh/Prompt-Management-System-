import asyncio
import logging

from huggingface_hub import InferenceClient
from huggingface_hub.errors import InferenceTimeoutError, HfHubHTTPError

from app.config import settings

logger = logging.getLogger(__name__)

_client = InferenceClient(
    provider="hf-inference",
    api_key=settings.huggingface_api_token,
)

# Cold starts on small models typically resolve in 10-30s (per current HF
# docs). We retry a few times with a short fixed wait rather than one long
# blocking wait, so a genuinely stuck call doesn't hang the refresh cycle
# forever, and so we log progress instead of going silent for a full minute.
_COLD_START_MAX_RETRIES = 4
_COLD_START_RETRY_DELAY_SEC = 15


class HFRateLimitError(Exception):
    """
    Raised when the free tier's hourly request cap is hit (HTTP 429).
    Distinct from HFUnavailableError so callers (the refresh job, Part 5)
    can tell 'stop calling HF for the rest of this cycle' apart from
    'this one model/request genuinely failed.'
    """
    pass


class HFUnavailableError(Exception):
    """
    Raised when HF returned a real error that isn't a cold start and isn't
    a rate limit — e.g. the model doesn't exist, isn't served by this
    provider, or the request was malformed. Not worth retrying.
    """
    pass


def _is_rate_limit(exc: HfHubHTTPError) -> bool:
    response = getattr(exc, "response", None)
    return response is not None and response.status_code == 429


async def _call_with_cold_start_retry(fn, *args, **kwargs):
    """
    Shared retry wrapper for both embedding and sentiment calls.

    InferenceTimeoutError = model is loading (cold start) -> wait and retry.
    HfHubHTTPError with 429 = rate limited -> raise immediately, do not
        retry, the caller decides what to do (Part 5: stop this refresh
        cycle, log what was skipped, pick it up next time).
    Any other HfHubHTTPError = genuine failure (bad model id, bad request,
        provider doesn't serve this model) -> raise immediately, retrying
        won't help.
    """
    last_error = None
    for attempt in range(1, _COLD_START_MAX_RETRIES + 1):
        try:
            # huggingface_hub's InferenceClient is synchronous; run it in a
            # thread so it doesn't block the FastAPI event loop.
            return await asyncio.to_thread(fn, *args, **kwargs)
        except InferenceTimeoutError as exc:
            last_error = exc
            logger.info(
                "HF cold start on attempt %d/%d, waiting %ds before retry.",
                attempt, _COLD_START_MAX_RETRIES, _COLD_START_RETRY_DELAY_SEC,
            )
            if attempt < _COLD_START_MAX_RETRIES:
                await asyncio.sleep(_COLD_START_RETRY_DELAY_SEC)
        except HfHubHTTPError as exc:
            if _is_rate_limit(exc):
                logger.warning("HF rate limit hit (429).")
                raise HFRateLimitError(str(exc)) from exc
            logger.error("HF request failed (non-cold-start, non-rate-limit): %s", exc)
            raise HFUnavailableError(str(exc)) from exc

    logger.error(
        "HF model still loading after %d attempts, giving up for now.",
        _COLD_START_MAX_RETRIES,
    )
    raise HFUnavailableError(
        f"Model did not warm up after {_COLD_START_MAX_RETRIES} attempts."
    ) from last_error


async def get_embedding(text: str) -> list[float]:
    """
    Embeds text using the configured embedding model. Returns a plain
    list[float] (not numpy) so it's directly JSON-serializable / easy to
    store in a plain dict-based in-memory index.
    """
    result = await _call_with_cold_start_retry(
        _client.feature_extraction, text, model=settings.hf_embedding_model
    )
    return result.tolist()


async def get_sentiment(text: str) -> tuple[str, float]:
    """
    Classifies sentiment. Returns (top_label, confidence) — the model
    returns all labels ranked by score; we only need the top one for
    Part 4's disagreement check.
    """
    result = await _call_with_cold_start_retry(
        _client.text_classification, text, model=settings.hf_sentiment_model
    )
    top = result[0]
    return top.label, top.score