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

def compute_tags(prompts_df: pd.DataFrame, reviews_df: pd.DataFrame) -> dict:
    """
    GET /api/analytics/tags — per tag: prompt count and average review
    score across those prompts, sorted by average score descending.

    Design decisions (confirmed in conversation):
    - All prompts carrying a tag are counted, regardless of whether
      they have reviews — a tag with prompts but no reviews is still
      meaningful (used but unreviewed), not something to hide.
    - Tags whose prompts have no reviews show averageScore: null,
      not 0 — returning 0 would imply a bad score rather than
      "no data yet," which is actively misleading.
    - tags field is a comma-separated string per prompt (confirmed from
      PromptResponse.java), so we split+explode before grouping.
    """
    if prompts_df.empty:
        return {"tags": []}

    # Split comma-separated tags string into individual tags,
    # one row per tag per prompt — so a prompt with "writing, gpt4"
    # becomes two rows, one for "writing" and one for "gpt4".
    exploded = (
        prompts_df[["id", "tags"]]
        .copy()
        .assign(tag=prompts_df["tags"].str.split(","))
        .explode("tag")
    )
    exploded["tag"] = exploded["tag"].str.strip()
    exploded = exploded[exploded["tag"].notna() & (exploded["tag"] != "")]

    # Count prompts per tag — before joining reviews, so prompts
    # with no reviews are still counted.
    prompt_counts = exploded.groupby("tag")["id"].nunique().rename("promptCount")

    # Join to reviews to compute average score per tag.
    # Left join on prompt id so tags with no reviews are preserved
    # (their score rows will be NaN after the join).
    if not reviews_df.empty:
        merged = exploded.merge(
            reviews_df[["promptId", "score"]],
            left_on="id",
            right_on="promptId",
            how="left",
        )
        avg_scores = merged.groupby("tag")["score"].mean().rename("averageScore")
    else:
        avg_scores = pd.Series(dtype="float64", name="averageScore")

    result = pd.concat([prompt_counts, avg_scores], axis=1)
    result["averageScore"] = result["averageScore"].round(2)

    # Sort by averageScore descending — NaN (no reviews) sorts last
    # naturally in pandas with na_position="last".
    result = result.sort_values("averageScore", ascending=False, na_position="last")

    tags_list = [
        {
            "tag": tag,
            "promptCount": int(row["promptCount"]),
            "averageScore": None if pd.isna(row["averageScore"]) else float(row["averageScore"]),
        }
        for tag, row in result.iterrows()
    ]

    return {"tags": tags_list}

def compute_leaderboard(prompts_df: pd.DataFrame, reviews_df: pd.DataFrame) -> dict:
    """
    GET /api/analytics/leaderboard — top 5 reviewers by review count,
    top and bottom 5 prompts by average score (only prompts with at
    least 2 reviews considered — threshold stated explicitly in the
    response per spec requirement, not buried in docs).

    Design decisions (confirmed in conversation):
    - minReviewsThreshold: 2 is included in the response body itself,
      not just documentation — the spec explicitly requires this to
      prevent a single 5-star review making a prompt look like the best.
    - If fewer than 5 prompts meet the threshold, we return however
      many do — not padded, not an error.
    - If ≤5 prompts meet the threshold, top and bottom lists may
      overlap (same prompt in both) — honest, not a bug.
    - Prompt id included alongside name so a frontend can link to it.
    - Ties in reviewer count broken by DataFrame order (first occurrence
      wins) — deterministic, acceptable for a demo leaderboard.
    """
    MIN_REVIEWS = 2

    # --- Top reviewers ---
    if reviews_df.empty:
        top_reviewers = []
    else:
        reviewer_counts = (
            reviews_df.groupby("reviewerName")["id"]
            .count()
            .rename("reviewCount")
            .reset_index()
            .sort_values("reviewCount", ascending=False)
            .head(5)
        )
        top_reviewers = [
            {
                "reviewerName": row["reviewerName"],
                "reviewCount": int(row["reviewCount"]),
            }
            for _, row in reviewer_counts.iterrows()
        ]

    # --- Top and bottom prompts by average score (≥ MIN_REVIEWS only) ---
    if reviews_df.empty or prompts_df.empty:
        top_prompts = []
        bottom_prompts = []
    else:
        # Aggregate reviews per prompt: average score + review count
        prompt_stats = (
            reviews_df.groupby("promptId")
            .agg(averageScore=("score", "mean"), reviewCount=("score", "count"))
            .reset_index()
        )

        # Apply threshold — prompts with fewer than MIN_REVIEWS excluded
        qualified = prompt_stats[prompt_stats["reviewCount"] >= MIN_REVIEWS].copy()
        qualified["averageScore"] = qualified["averageScore"].round(2)

        # Join to prompts to get name alongside id
        qualified = qualified.merge(
            prompts_df[["id", "name"]],
            left_on="promptId",
            right_on="id",
            how="left",
        )

        def format_prompt_rows(df: pd.DataFrame) -> list[dict]:
            return [
                {
                    "id": row["promptId"],
                    "name": row["name"],
                    "averageScore": float(row["averageScore"]),
                    "reviewCount": int(row["reviewCount"]),
                }
                for _, row in df.iterrows()
            ]

        top_prompts = format_prompt_rows(
            qualified.sort_values("averageScore", ascending=False).head(5)
        )
        bottom_prompts = format_prompt_rows(
            qualified.sort_values("averageScore", ascending=True).head(5)
        )

    return {
        "minReviewsThreshold": MIN_REVIEWS,
        "topReviewers": top_reviewers,
        "topPrompts": top_prompts,
        "bottomPrompts": bottom_prompts,
    }

def compute_correlation(prompts_df: pd.DataFrame, reviews_df: pd.DataFrame) -> dict:
    """
    GET /api/analytics/correlation — Pearson correlation between prompt
    content length (character count) and that prompt's average review score.

    Design decisions (confirmed in conversation):
    - Sample unit is per-prompt (one data point per prompt), not per-review.
      Average score per prompt is computed first, then paired with content length.
    - Prompts with zero reviews are excluded — can't correlate a missing score.
    - Floor of 3 data points: below this, Pearson correlation is mathematically
      meaningless (2 points always produce ±1.0 regardless of real relationship),
      so we return null rather than a misleading precise-looking number.
    - Caveat is always present in the response regardless of sample size or
      coefficient value — the spec explicitly requires this as data science
      content, not decoration.
    """
    MIN_SAMPLE_SIZE = 3

    CAVEAT = (
        "Correlation is not causation — a positive or negative coefficient does "
        "not mean prompt length drives review scores. With a small sample size "
        "(generally under 30), this number is likely noise and should not be used "
        "to draw conclusions. Always consider the sample size alongside the "
        "coefficient before acting on this finding."
    )

    if prompts_df.empty or reviews_df.empty:
        return {
            "pearsonCorrelation": None,
            "sampleSize": 0,
            "caveat": CAVEAT,
        }

    # Compute average score per prompt
    avg_scores = (
        reviews_df.groupby("promptId")["score"]
        .mean()
        .rename("averageScore")
        .reset_index()
    )

    # Compute content length per prompt
    prompts_with_length = prompts_df[["id", "content"]].copy()
    prompts_with_length["contentLength"] = prompts_with_length["content"].str.len()

    # Join — only prompts with at least one review survive (inner join)
    merged = avg_scores.merge(
        prompts_with_length[["id", "contentLength"]],
        left_on="promptId",
        right_on="id",
        how="inner",
    )

    sample_size = len(merged)

    if sample_size < MIN_SAMPLE_SIZE:
        return {
            "pearsonCorrelation": None,
            "sampleSize": sample_size,
            "caveat": (
                f"Sample size ({sample_size}) is below the minimum threshold "
                f"({MIN_SAMPLE_SIZE}) required to compute a meaningful correlation. "
                f"With fewer than {MIN_SAMPLE_SIZE} data points, Pearson correlation "
                f"is mathematically unreliable regardless of what value it produces. "
                + CAVEAT
            ),
        }

    # pandas .corr() computes Pearson by default
    correlation = merged["contentLength"].corr(merged["averageScore"])

    # corr() returns NaN if one Series has zero variance (all values identical)
    # e.g. all prompts have the same score — mathematically undefined, not zero
    if pd.isna(correlation):
        return {
            "pearsonCorrelation": None,
            "sampleSize": sample_size,
            "caveat": (
                "Correlation could not be computed — one or both variables have "
                "zero variance (e.g. all prompts received the same average score). "
                + CAVEAT
            ),
        }

    return {
        "pearsonCorrelation": round(float(correlation), 4),
        "sampleSize": sample_size,
        "caveat": CAVEAT,
    }