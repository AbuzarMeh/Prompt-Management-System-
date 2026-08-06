from fastapi import APIRouter, Depends, HTTPException, Query

from app.security.jwt_verifier import verify_jwt
from app.services.data_collector import fetch_prompts_dataframe, fetch_reviews_dataframe
from app.services.analytics_engine import (
    compute_overview,
    compute_trends,
    compute_tags,
    compute_leaderboard,
    compute_correlation,
)

router = APIRouter(prefix="/api/analytics", dependencies=[Depends(verify_jwt)])


@router.get("/overview")
async def get_overview():
    prompts_df = await fetch_prompts_dataframe()
    reviews_df = await fetch_reviews_dataframe()
    return compute_overview(prompts_df, reviews_df)


@router.get("/trends")
async def get_trends(
    interval: str = Query(default="day"),
    days: int = Query(default=30, gt=0),
):
    prompts_df = await fetch_prompts_dataframe()
    reviews_df = await fetch_reviews_dataframe()

    try:
        return compute_trends(prompts_df, reviews_df, interval, days)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/tags")
async def get_tags():
    prompts_df = await fetch_prompts_dataframe()
    reviews_df = await fetch_reviews_dataframe()
    return compute_tags(prompts_df, reviews_df)


@router.get("/leaderboard")
async def get_leaderboard():
    prompts_df = await fetch_prompts_dataframe()
    reviews_df = await fetch_reviews_dataframe()
    return compute_leaderboard(prompts_df, reviews_df)


@router.get("/correlation")
async def get_correlation():
    prompts_df = await fetch_prompts_dataframe()
    reviews_df = await fetch_reviews_dataframe()
    return compute_correlation(prompts_df, reviews_df)