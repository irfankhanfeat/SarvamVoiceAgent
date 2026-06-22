import asyncio
import base64
import pyaudio
from sarvamai import AsyncSarvamAI, AudioOutput
from config.settings import SARVAM_API_KEY, LANGUAGE_CODE, logger

class TTSStreamer:
    def __init__(self):
        self.client = AsyncSarvamAI(api_subscription_key=SARVAM_API_KEY)
        self.p = pyaudio.PyAudio()
        
        self.playback_stream = self.p.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=24000, 
            output=True
        )

    async def process_and_play(self, token_queue: asyncio.Queue):
        """Processes streamed text chunks and pipes them through Sarvam TTS WebSocket"""
        try:
            async with self.client.text_to_speech_streaming.connect(model="bulbul:v3") as ws:
                # Dynamic adjustment using config rules
                await ws.configure(target_language_code=LANGUAGE_CODE, speaker="shubh")
                logger.info("[AGENT BEHAVIOR] Sarvam TTS Streaming Channel setup complete.")
                
                while True:
                    token = await token_queue.get()
                    if token == "<END_OF_STREAM>":
                        await ws.flush() 
                        token_queue.task_done()
                        break
                    
                    await ws.convert(token)
                    
                    try:
                        message = await asyncio.wait_for(ws.recv(), timeout=0.002)
                        if isinstance(message, AudioOutput):
                            raw_audio = base64.b64decode(message.data.audio)
                            self.playback_stream.write(raw_audio)
                    except asyncio.TimeoutError:
                        pass
                    
                    token_queue.task_done()
                    
            logger.info("[AGENT BEHAVIOR] Audio block conversion finalized.")
        except Exception as e:
            logger.error(f"[AGENT BEHAVIOR] Error in TTS stream rendering loop: {e}")