from fastapi import APIRouter, Depends

from app.security.jwt_verifier import verify_jwt
from app.state.review_store import review_store

router = APIRouter(prefix="/api/ml", tags=["review-quality"])


@router.get("/review-quality", dependencies=[Depends(verify_jwt)])
async def review_quality():
    """
    Reads from review_store, populated by the scheduled incremental
    refresh (Part 5) — no live HF calls happen on this request anymore,
    closing the rate-limit gap flagged when this endpoint was first built.
    """
    from app.services.review_quality import expected_direction, is_disagreement, build_reason
    from app.config import settings

    entries = review_store.get_all()
    results = []

    for review_id, entry in entries.items():
        review = entry["review"]
        label = entry["sentiment_label"]
        confidence = entry["sentiment_confidence"]
        score = review["score"]

        if label is None:
            flagged = False
            reason = None
        else:
            expected = expected_direction(score)
            flagged = (
                is_disagreement(expected, label)
                and confidence >= settings.sentiment_confidence_threshold
            )
            reason = build_reason(score, expected, label, confidence) if flagged else None

        results.append({
            "reviewId": review_id,
            "promptId": review["promptId"],
            "reviewerName": review["reviewerName"],
            "score": score,
            "feedback": review["feedback"],
            "sentimentLabel": label,
            "sentimentConfidence": confidence,
            "flagged": flagged,
            "reason": reason,
        })

    results.sort(key=lambda r: r["flagged"], reverse=True)
    return {"totalReviews": len(results), "results": results}