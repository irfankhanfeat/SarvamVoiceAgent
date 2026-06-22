import asyncio
from sarvamai import AsyncSarvamAI
from config.settings import SARVAM_API_KEY, LLM_MODEL, logger

class LLMStreamer:
    def __init__(self):
        self.client = AsyncSarvamAI(api_subscription_key=SARVAM_API_KEY)

    async def generate_response_stream(self, prompt: str, token_queue: asyncio.Queue):
        """Pipes real-time generation output directly into token distribution arrays"""
        logger.info(f"[AGENT BEHAVIOR] Querying Sarvam LLM ({LLM_MODEL}) for prompt: '{prompt}'")
        
        try:
            # CORRECT SDK SYNTAX: Expose directly as a callable method on completions
            response_stream = await self.client.chat.completions(
                model=LLM_MODEL,
                messages=[
                    {
                        "role": "system", 
                        "content": "You are a helpful, low-latency voice assistant. CRITICAL: You must answer short, concise, and ONLY in English, regardless of the input language."
                    },
                    {"role": "user", "content": prompt}
                ],
                stream=True,
                reasoning_effort=None # Disable thinking blocks for sub-second real-time responsiveness
            )

            for chunk in response_stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    token = chunk.choices[0].delta.content
                    logger.debug(f"[AGENT BEHAVIOR] Token Received from LLM: {token}")
                    await token_queue.put(token)
            
            # Use a terminal token indicator to flag stream exhaustion
            await token_queue.put("<END_OF_STREAM>")
            logger.info("[AGENT BEHAVIOR] Completed LLM response sequence stream successfully.")

        except Exception as e:
            logger.error(f"[AGENT BEHAVIOR] LLM processing broke down: {e}")
            await token_queue.put("<END_OF_STREAM>")