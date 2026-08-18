from fastapi import APIRouter, Depends

from app.security.jwt_verifier import verify_jwt
from app.services.data_collector import fetch_reviews
from app.services.review_quality import check_review_quality
router = APIRouter(prefix="/api/ml", tags=["review-quality"])


@router.get("/review-quality", dependencies=[Depends(verify_jwt)])
async def review_quality():
    """
    Fetches all reviews fresh and scores each one's feedback against its
    numeric score, live — not from a cached/refreshed store like search.
    Flagged reviews are sorted first, per Part 4's requirement.

    Note: unlike /api/ml/search, this endpoint does not use the
    incrementally-refreshed vector_store (Part 5 applies only to
    embeddings). This calls Hugging Face live on every request. This is
    an intentional scope choice for Week 4 — acceptable for a small
    review set, but would need the same incremental-refresh treatment
    as embeddings if the dataset grew large enough to hit rate limits
    on every page load.
    """
    reviews = await fetch_reviews()

    results = []
    for r in reviews:
        if not r.get("feedback", "").strip():
            continue
        results.append(await check_review_quality(r))

    results.sort(key=lambda r: r["flagged"], reverse=True)

    return {"totalReviews": len(results), "results": results}