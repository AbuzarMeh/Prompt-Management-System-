import pandas as pd


def compute_overview(prompts_df: pd.DataFrame, reviews_df: pd.DataFrame) -> dict:
    """
    GET /api/analytics/overview — total prompts, total reviews, overall
    average review score, count of prompts with an attachment, and the
    single most-used tag.

    "Most used tag" requires splitting the comma-separated `tags` string
    per prompt (confirmed from PromptResponse.java — tags is a single
    string, not a list) before counting, since one prompt can carry
    multiple tags.
    """
    total_prompts = len(prompts_df)
    total_reviews = len(reviews_df)

    overall_average_score = (
        round(reviews_df["score"].mean(), 2) if not reviews_df.empty else None
    )

    prompts_with_attachment = (
        int(prompts_df["attachmentUrl"].notna().sum())
        if not prompts_df.empty and "attachmentUrl" in prompts_df.columns
        else 0
    )

    most_used_tag = None
    if not prompts_df.empty and "tags" in prompts_df.columns:
        all_tags = (
            prompts_df["tags"]
            .dropna()
            .str.split(",")
            .explode()
            .str.strip()
        )
        all_tags = all_tags[all_tags != ""]
        if not all_tags.empty:
            most_used_tag = all_tags.value_counts().idxmax()

    return {
        "totalPrompts": total_prompts,
        "totalReviews": total_reviews,
        "overallAverageScore": overall_average_score,
        "promptsWithAttachment": prompts_with_attachment,
        "mostUsedTag": most_used_tag,
    }

def compute_trends(
    prompts_df: pd.DataFrame,
    reviews_df: pd.DataFrame,
    interval: str,
    days: int,
) -> dict:
    """
    GET /api/analytics/trends?interval=day|week&days=30 — prompts created
    and reviews submitted, bucketed by day or week over a fixed window
    of `days` days ending today (not shifted by data's actual range).

    Design decisions (confirmed in conversation, not spec-mandated):
    - Buckets are zero-filled for days/weeks with no activity, rather
      than omitted — an absent bucket would misleadingly look like
      "no data" instead of "confirmed zero."
    - Week buckets use pandas' default W-SUN (Sunday-ending) convention.
    - interval values other than "day"/"week" raise ValueError, which
      the router turns into a 400 — not silently defaulted.

    KNOWN LIMITATION (deliberate, not a bug): for interval="week", a
    small `days` value can produce zero buckets if no week-ending
    boundary (Sunday) falls inside [start, end], and a bucket's date
    is the week's *ending* Sunday, representing the full 7-day week.

    BUG FIX (found in testing): dates must be filtered against a
    window rounded DOWN to the nearest Monday for interval="week",
    not against the raw `start`. Filtering against the raw `start`
    would silently truncate the partial week at the beginning of the
    window before resampling — producing a bucket that appears in the
    output looking complete, but whose count is wrong (undercounted)
    depending on `days`, rather than the bucket being honestly absent.
    This only affects which raw rows are gathered before resampling;
    the reported output window (which buckets appear) is unchanged.
    """
    if interval not in ("day", "week"):
        raise ValueError(f"interval must be 'day' or 'week', got '{interval}'")

    freq = "D" if interval == "day" else "W"

    end = pd.Timestamp.now().normalize()
    start = end - pd.Timedelta(days=days - 1)

    if interval == "week":
        # Round down to the Monday that starts the week containing `start`,
        # so resampling has the full week's data available rather than a
        # partial, silently-truncated slice.
        filter_start = start - pd.Timedelta(days=start.dayofweek)
    else:
        filter_start = start

    def bucket_counts(df: pd.DataFrame, date_col: str) -> pd.Series:
        if df.empty or date_col not in df.columns:
            dates = pd.Series(dtype="datetime64[ns]")
        else:
            dates = pd.to_datetime(df[date_col]).dt.normalize()
            dates = dates[(dates >= filter_start) & (dates <= end)]

        s = pd.Series(1, index=dates)
        return s.resample(freq).sum() if not s.empty else pd.Series(dtype="int64")

    prompt_counts = bucket_counts(prompts_df, "createdAt")
    review_counts = bucket_counts(reviews_df, "reviewedAt")

    full_index = pd.date_range(start=start, end=end, freq=freq)

    prompt_counts = prompt_counts.reindex(full_index, fill_value=0)
    review_counts = review_counts.reindex(full_index, fill_value=0)

    buckets = [
        {
            "date": bucket_date.strftime("%Y-%m-%d"),
            "promptsCreated": int(prompt_counts.get(bucket_date, 0)),
            "reviewsSubmitted": int(review_counts.get(bucket_date, 0)),
        }
        for bucket_date in full_index
    ]

    return {
        "interval": interval,
        "days": days,
        "buckets": buckets,
    }