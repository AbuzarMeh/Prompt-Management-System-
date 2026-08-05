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