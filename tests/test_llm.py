import asyncio
import os
import sys
from sarvamai import AsyncSarvamAI

API_KEY = os.getenv("SARVAM_API_KEY")
if not API_KEY:
    print("CRITICAL: Set your SARVAM_API_KEY environment variable first!")
    sys.exit(1)

async def test_llm():
    client = AsyncSarvamAI(api_subscription_key=API_KEY)
    print("[2/3] Querying Sarvam Chat Completion model (sarvam-30b)...")
    
    response_stream = await client.chat.completions(
        model="sarvam-30b",
        messages=[
            {"role": "system", "content": "You are a voice assistant. Answer concisely in English."},
            {"role": "user", "content": "Tell me a 2-sentence joke about programming."}
        ],
        stream=True,
        reasoning_effort=None # Turns off deep thinking tokens for lower latency
    )
    
    print("\n>>> LLM Streaming Output:")
    # FIX: Changed standard 'for' to 'async for' to handle the asynchronous stream generator cleanly
    async for chunk in response_stream:
        if chunk.choices and chunk.choices[0].delta.content:
            print(chunk.choices[0].delta.content, end="", flush=True)
    print("\n\n[SUCCESS] LLM Streaming complete.")

if __name__ == "__main__":
    asyncio.run(test_llm())