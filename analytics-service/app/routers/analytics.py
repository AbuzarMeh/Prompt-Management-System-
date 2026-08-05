from fastapi import APIRouter, Depends

from app.security.jwt_verifier import verify_jwt
from app.services.data_collector import fetch_prompts_dataframe, fetch_reviews_dataframe
from app.services.analytics_engine import compute_overview

router = APIRouter(prefix="/api/analytics", dependencies=[Depends(verify_jwt)])


@router.get("/overview")
async def get_overview():
    """
    NOTE: live-fetches on every request for now (Part 4 built ahead of
    Part 5's scheduled snapshot, deliberately — see conversation). Will
    be refactored to read from the cached snapshot once the scheduler
    exists, rather than hitting prompt-service/review-service on every call.
    """
    prompts_df = await fetch_prompts_dataframe()
    reviews_df = await fetch_reviews_dataframe()

    return compute_overview(prompts_df, reviews_df)