from fastapi import APIRouter, Depends, HTTPException, Query

from app.security.jwt_verifier import verify_jwt
from app.services.hf_client import get_embedding, HFRateLimitError, HFUnavailableError
from app.services.search_engine import rank_by_similarity
from app.state.vector_store import vector_store

router = APIRouter(prefix="/api/ml", tags=["search"])


@router.get("/search", dependencies=[Depends(verify_jwt)])
async def search_prompts(q: str = Query(..., min_length=1), top_k: int = Query(5, ge=1, le=50)):
    """
    Embeds the query text fresh, then ranks all stored prompt vectors
    against it by cosine similarity.
    """
    try:
        query_vector = await get_embedding(q)
    except HFRateLimitError:
        raise HTTPException(status_code=503, detail="Hugging Face rate limit reached, try again shortly.")
    except HFUnavailableError as exc:
        raise HTTPException(status_code=502, detail=f"Embedding service unavailable: {exc}")

    results = rank_by_similarity(query_vector, top_k=top_k)
    return {"query": q, "results": results}


@router.get("/prompts/{prompt_id}/similar", dependencies=[Depends(verify_jwt)])
async def similar_prompts(prompt_id: str, top_k: int = Query(5, ge=1, le=50)):
    """
    Uses an existing prompt's already-stored vector as the query, so no
    fresh HF call is needed — matches Part 3's requirement exactly.
    """
    entry = vector_store.get(prompt_id)
    if entry is None:
        raise HTTPException(status_code=404, detail=f"No embedding found for prompt {prompt_id}.")

    results = rank_by_similarity(entry["vector"], top_k=top_k, exclude_id=prompt_id)
    return {"prompt_id": prompt_id, "results": results}