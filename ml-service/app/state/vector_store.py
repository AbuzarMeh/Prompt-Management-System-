import threading


class VectorStore:
    """
    In-memory store mapping prompt id -> (embedding vector, prompt dict,
    last-embedded updatedAt). Kept as one mutable dict rather than
    separate parallel structures, so a single .update() call can't leave
    vectors and prompt metadata out of sync with each other.

    Uses an explicit threading.Lock, unlike analytics-service's
    SnapshotStore which relies on GIL atomicity for single-attribute
    writes — Part 5's incremental refresh does a read-check-then-write
    per prompt (read last updatedAt, compare, maybe write a new vector),
    which is not a single atomic operation, so GIL atomicity alone isn't
    enough to prevent a reader seeing a half-updated entry.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._entries: dict[str, dict] = {}
        # entries[prompt_id] = {
        #     "vector": list[float],
        #     "prompt": dict,        # full prompt object, for search results
        #     "embedded_updated_at": str,  # updatedAt at time of embedding
        # }

    def get(self, prompt_id: str) -> dict | None:
        with self._lock:
            return self._entries.get(prompt_id)

    def get_all(self) -> dict[str, dict]:
        with self._lock:
            # Shallow copy so callers iterating don't hold the lock and
            # don't see a mutation mid-iteration.
            return dict(self._entries)

    def set(self, prompt_id: str, vector: list[float], prompt: dict, embedded_updated_at: str):
        with self._lock:
            self._entries[prompt_id] = {
                "vector": vector,
                "prompt": prompt,
                "embedded_updated_at": embedded_updated_at,
            }

    def delete(self, prompt_id: str):
        with self._lock:
            self._entries.pop(prompt_id, None)

    def prune_missing(self, current_ids: set[str]):
        """
        Removes entries for prompts that no longer exist upstream
        (deleted since last refresh). Called by Part 5's refresh job.
        """
        with self._lock:
            stale = [pid for pid in self._entries if pid not in current_ids]
            for pid in stale:
                del self._entries[pid]


vector_store = VectorStore()