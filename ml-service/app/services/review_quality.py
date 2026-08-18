from app.services.hf_client import get_sentiment, HFRateLimitError, HFUnavailableError
from app.config import settings


def expected_direction(score: int) -> str | None:
    """
    Maps a 1-5 review score to an expected sentiment direction.
    4-5 -> positive, 1-2 -> negative, 3 -> None (no expectation; a
    review with a middling score isn't clearly "supposed" to read as
    positive or negative, so it's never flaggable — see README for
    the full reasoning).
    """
    if score >= 4:
        return "positive"
    if score <= 2:
        return "negative"
    return None


def is_disagreement(expected: str | None, actual_label: str) -> bool:
    """
    A neutral model read is treated as agreement with either direction,
    not as its own contradiction — it doesn't clearly contradict the
    score either way, so calling it a disagreement would be reading
    more into "neutral" than it actually says.
    """
    if expected is None:
        return False
    if actual_label == "neutral":
        return False
    return actual_label != expected


def build_reason(score: int, expected: str | None, actual_label: str, confidence: float) -> str | None:
    if not is_disagreement(expected, actual_label):
        return None
    return (
        f"Score of {score}/5 suggests {expected} feedback, but the model read "
        f"the written feedback as {actual_label} (confidence {confidence:.2f})."
    )


async def check_review_quality(review: dict) -> dict:
    """
    Scores a single review's feedback text against its numeric score.
    Returns the review's data plus sentiment, flagged status, and reason.
    Reviews with empty feedback are skipped by the caller (Part 4 spec:
    "every review with non-empty feedback text"), not scored as neutral.
    """
    score = review["score"]
    feedback = review["feedback"]

    try:
        label, confidence = await get_sentiment(feedback)
    except (HFRateLimitError, HFUnavailableError) as exc:
        # A single review's sentiment failing shouldn't break the whole
        # endpoint response — mark it unscored rather than crash.
        return {
            "reviewId": review["id"],
            "promptId": review["promptId"],
            "reviewerName": review["reviewerName"],
            "score": score,
            "feedback": feedback,
            "sentimentLabel": None,
            "sentimentConfidence": None,
            "flagged": False,
            "reason": f"Sentiment check unavailable: {exc}",
        }

    expected = expected_direction(score)
    flagged = (
        is_disagreement(expected, label)
        and confidence >= settings.sentiment_confidence_threshold
    )
    reason = build_reason(score, expected, label, confidence) if flagged else None

    return {
        "reviewId": review["id"],
        "promptId": review["promptId"],
        "reviewerName": review["reviewerName"],
        "score": score,
        "feedback": feedback,
        "sentimentLabel": label,
        "sentimentConfidence": confidence,
        "flagged": flagged,
        "reason": reason,
    }