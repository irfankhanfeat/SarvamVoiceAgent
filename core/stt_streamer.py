import asyncio
import base64
import pyaudio
from sarvamai import AsyncSarvamAI
from config.settings import RATE, CHANNELS, CHUNK, SARVAM_API_KEY, LANGUAGE_CODE, logger

class STTStreamer:
    def __init__(self):
        self.p = pyaudio.PyAudio()
        self.client = AsyncSarvamAI(api_subscription_key=SARVAM_API_KEY)

    async def _send_audio_loop(self, ws, mic_stream):
        """Task 1: Constantly captures mic bytes, encodes them, and pushes them up immediately"""
        logger.info("[AGENT BEHAVIOR] Audio sending loop activated.")
        try:
            while True:
                # Run the blocking mic read in an external thread executor to keep the event loop alive
                raw_bytes = await asyncio.to_thread(
                    mic_stream.read, CHUNK, exception_on_overflow=False
                )
                
                # Base64 stringify to satisfy the SDK's schema rules
                b64_audio_string = base64.b64encode(raw_bytes).decode('utf-8')
                
                # Push payload up to Sarvam
                await ws.transcribe(
                    audio=b64_audio_string,
                    encoding="audio/wav",  # Literal accepted by internal Pydantic layers
                    sample_rate=RATE
                )
                await asyncio.sleep(0.001)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"[AGENT BEHAVIOR] Error in audio sender loop: {e}")

    async def _receive_transcript_loop(self, ws, text_queue):
        """Task 2: Asynchronously catches transcripts returned from Sarvam"""
        logger.info("[AGENT BEHAVIOR] Transcript receiving loop activated.")
        try:
            # Yield control immediately to the socket connection listener
            async for message in ws:
                if message.type == "data" and message.data.transcript:
                    transcript = message.data.transcript.strip()
                    logger.info(f"[AGENT BEHAVIOR] STT Live Transcript Parsed: '{transcript}'")
                    
                    # If Sarvam confirms a finalized utterance sentence structure boundary
                    if getattr(message.data, "is_final", True): 
                        await text_queue.put(transcript)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"[AGENT BEHAVIOR] Error in transcript receiver loop: {e}")

    async def stream_mic_to_stt(self, text_queue: asyncio.Queue):
        """Orchestrates bidirectional STT messaging streams concurrently"""
        try:
            logger.info("[AGENT BEHAVIOR] Initializing Sarvam SDK STT Streaming connection...")
            
            async with self.client.speech_to_text_streaming.connect(
                model="saaras:v3",
                mode="transcribe",
                language_code=LANGUAGE_CODE,
                sample_rate=RATE,
                input_audio_codec="pcm_s16le"  # Defines your raw mic structure to the backend
            ) as ws:
                
                logger.info("[AGENT BEHAVIOR] Handshake Success! Sarvam STT Connected via SDK.")

                # Open microphone stream safely
                mic_stream = self.p.open(
                    format=pyaudio.paInt16,
                    channels=CHANNELS,
                    rate=RATE,
                    input=True,
                    frames_per_buffer=CHUNK
                )
                
                logger.info("[AGENT BEHAVIOR] Microphone active. Speak now...")

                # Spawn concurrent background tasks for seamless full-duplex communication
                send_task = asyncio.create_task(self._send_audio_loop(ws, mic_stream))
                receive_task = asyncio.create_task(self._receive_transcript_loop(ws, text_queue))

                # Keep tasks alive until the session is terminated
                await asyncio.gather(send_task, receive_task)

        except Exception as e:
            logger.error(f"[AGENT BEHAVIOR] Error inside STT orchestrator: {e}")