"""
Temporary script to manually seed vector_store so we can test Part 3's
search endpoints before Part 5 (real scheduled refresh) exists.
Not committed — delete once Part 5 is built.
"""
import asyncio
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

from app.services.auth_client import auth_client
from app.services.data_collector import fetch_prompts
from app.services.hf_client import get_embedding
from app.state.vector_store import vector_store


async def main():
    await auth_client.login()
    prompts = await fetch_prompts()
    print(f"Fetched {len(prompts)} prompts.")

    for p in prompts:
        vector = await get_embedding(p["content"])
        vector_store.set(p["id"], vector, p, p["updatedAt"])
        print(f"Embedded: {p['name']!r}")

    print(f"\nDone. {len(vector_store.get_all())} prompts in vector_store.")

    # Keep the process alive so vector_store isn't lost when the script
    # exits — instead, run a quick search right here to prove it works.
    from app.services.search_engine import rank_by_similarity
    query_vector = await get_embedding("summarizing long articles")
    results = rank_by_similarity(query_vector, top_k=3)
    print("\n--- Test search: 'summarizing long articles' ---")
    for r in results:
        print(f"  {r['score']:.3f}  {r['prompt']['name']}")


asyncio.run(main())