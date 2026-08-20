import threading


class ReviewStore:
    """
    Same shape and locking rationale as VectorStore — in-memory, keyed by
    review id, one mutable dict so sentiment result and the review data
    it was computed from never get out of sync with each other.

    Reviews have no updatedAt field (unlike prompts) — per
    prompt-review-service's Review entity, only reviewedAt (creation
    time) exists, and there's no review-edit endpoint. So "changed since
    last check" is detected by comparing feedback text directly, not a
    timestamp — if the stored feedback string differs from the current
    one, or the review is new, it gets re-scored.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._entries: dict[str, dict] = {}
        # entries[review_id] = {
        #     "review": dict,
        #     "feedback_at_last_check": str,
        #     "sentiment_label": str | None,
        #     "sentiment_confidence": float | None,
        # }

    def get(self, review_id: str) -> dict | None:
        with self._lock:
            return self._entries.get(review_id)

    def get_all(self) -> dict[str, dict]:
        with self._lock:
            return dict(self._entries)

    def set(self, review_id: str, review: dict, feedback: str, label: str | None, confidence: float | None):
        with self._lock:
            self._entries[review_id] = {
                "review": review,
                "feedback_at_last_check": feedback,
                "sentiment_label": label,
                "sentiment_confidence": confidence,
            }

    def prune_missing(self, current_ids: set[str]):
        with self._lock:
            stale = [rid for rid in self._entries if rid not in current_ids]
            for rid in stale:
                del self._entries[rid]


review_store = ReviewStore()