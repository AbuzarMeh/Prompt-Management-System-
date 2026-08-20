import numpy as np

from app.state.vector_store import vector_store


def cosine_similarity(a: list[float], b: list[float]) -> float:
    a_arr = np.array(a)
    b_arr = np.array(b)
    denom = np.linalg.norm(a_arr) * np.linalg.norm(b_arr)
    if denom == 0:
        return 0.0
    return float(np.dot(a_arr, b_arr) / denom)


def rank_by_similarity(query_vector: list[float], top_k: int, exclude_id: str | None = None) -> list[dict]:
    """
    Computes similarity between query_vector and every stored prompt
    vector, returns the top_k highest first. Each result includes the
    full prompt dict plus its similarity score, so a caller can judge
    a low-scoring result rather than trust the ranking blindly.
    """
    entries = vector_store.get_all()
    scored = []

    for prompt_id, entry in entries.items():
        if prompt_id == exclude_id:
            continue
        score = cosine_similarity(query_vector, entry["vector"])
        scored.append({
            "id": prompt_id,
            "score": score,
            "prompt": entry["prompt"],
        })

    scored.sort(key=lambda item: item["score"], reverse=True)
    return scored[:top_k]