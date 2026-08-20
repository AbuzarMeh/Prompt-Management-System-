import asyncio
from app.services.hf_client import get_embedding, get_sentiment

async def main():
    vec = await get_embedding("Summarize long documents")
    print(f"embedding len: {len(vec)}")
    label, score = await get_sentiment("This was a great experience")
    print(f"sentiment: {label} ({score})")

asyncio.run(main())