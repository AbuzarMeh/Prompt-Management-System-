from fastapi import APIRouter, Depends, HTTPException, Query

from app.security.jwt_verifier import verify_jwt
from app.state.snapshot import current_snapshot
from app.services.analytics_engine import (
    compute_overview,
    compute_trends,
    compute_tags,
    compute_leaderboard,
    compute_correlation,
)

router = APIRouter(prefix="/api/analytics", dependencies=[Depends(verify_jwt)])


@router.get("/overview")
def get_overview():
    return compute_overview(current_snapshot.prompts_df, current_snapshot.reviews_df, current_snapshot.last_refreshed_at)


@router.get("/trends")
def get_trends(
    interval: str = Query(default="day"),
    days: int = Query(default=30, gt=0),
):
    try:
        return compute_trends(
            current_snapshot.prompts_df,
            current_snapshot.reviews_df,
            interval,
            days,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/tags")
def get_tags():
    return compute_tags(current_snapshot.prompts_df, current_snapshot.reviews_df)


@router.get("/leaderboard")
def get_leaderboard():
    return compute_leaderboard(current_snapshot.prompts_df, current_snapshot.reviews_df)


@router.get("/correlation")
def get_correlation():
    return compute_correlation(current_snapshot.prompts_df, current_snapshot.reviews_df)