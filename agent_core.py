# agent_core.py

from sarvamai import AsyncSarvamAI

class VoiceAgentCore:
    def __init__(self, api_key):
        self.client = AsyncSarvamAI(api_subscription_key=api_key)

    async def process_text(self, text):
        response = await self.client.chat.completions(
            model="sarvam-30b",
            messages=[
                {"role": "system", "content": "You are a fast voice assistant. Keep replies short."},
                {"role": "user", "content": text}
            ]
        )
        return response.choices[0].message.content

    async def text_to_speech_stream(self, text):
        async with self.client.text_to_speech_streaming.connect(
            model="bulbul:v3"
        ) as ws:
            await ws.configure(target_language_code="en-IN")

            await ws.convert(text)
            await ws.flush()

            async for msg in ws:
                if msg.data.audio:
                    yield msg.data.audio