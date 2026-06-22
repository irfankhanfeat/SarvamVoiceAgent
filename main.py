# import asyncio
# import base64
# import os
# import sys
# import pyaudio
# import miniaudio
# from loguru import logger
# from sarvamai import AsyncSarvamAI, AudioOutput

# # Configure log formatting for clear behavioral tracking
# logger.remove()
# logger.add(
#     sys.stdout, 
#     format="<green>{time:HH:mm:ss.SSS}</green> | <level>{level: <7}</level> | <cyan>{message}</cyan>"
# )

# API_KEY = os.getenv("SARVAM_API_KEY")
# if not API_KEY:
#     logger.critical("CRITICAL: Set your SARVAM_API_KEY environment variable first!")
#     sys.exit(1)

# RATE = 16000
# CHUNK = 1024

# class SarvamE2EAgent:
#     def __init__(self):
#         self.client = AsyncSarvamAI(api_subscription_key=API_KEY)
#         self.p = pyaudio.PyAudio()
#         self.transcript_queue = asyncio.Queue()
#         self.response_text_queue = asyncio.Queue() # Routes fully built sentences safely

#     async def run_stt_pipeline(self):
#         """Task 1: Captures mic input and streams it up to Sarvam STT"""
#         try:
#             async with self.client.speech_to_text_streaming.connect(
#                 model="saaras:v3", 
#                 mode="translate", 
#                 language_code="en-IN", 
#                 sample_rate=RATE, 
#                 input_audio_codec="pcm_s16le"
#             ) as ws:
#                 self.stt_ws = ws
#                 logger.info("[BEHAVIOR] STT Stream Connected.")
                
#                 # mic = self.p.open(format=pyaudio.paInt16, channels=1, rate=RATE, input=True, frames_per_buffer=CHUNK)
#                 # logger.warning(">>> AGENT ACTIVE: Start speaking now...")
            
#                 # async def mic_pusher():
#                 #     while True:
#                 #         data = await asyncio.to_thread(mic.read, CHUNK, exception_on_overflow=False)
#                 #         b64_audio = base64.b64encode(data).decode('utf-8')
#                 #         await ws.transcribe(audio=b64_audio, encoding="audio/wav")
#                 #         await asyncio.sleep(0.001)

#                 async def process_audio_chunk(self, audio_bytes):
#                                     # Convert to base64 for Sarvam STT
#                                     b64_audio = base64.b64encode(audio_bytes).decode("utf-8")

#                                     # Send to STT websocket (you need persistent connection)
#                                     await self.stt_ws.transcribe(audio=b64_audio, encoding="audio/wav")
                                    
#                 async def transcript_poller():
#                     async for response in ws:
#                         if hasattr(response, 'data') and response.data.transcript:
#                             text = response.data.transcript.strip()
#                             logger.info(f"[BEHAVIOR] Captured Transcript: '{text}'")
                            
#                             if getattr(response.data, "is_final", True):
#                                 await self.transcript_queue.put(text)

#                 # await asyncio.gather(mic_pusher(), transcript_poller())
#                 await transcript_poller()
#         except Exception as e:
#             logger.error(f"Error in STT Execution Engine: {e}")

#     async def run_llm_pipeline(self):
#         """Task 2: Queries LLM and safely aggregates tokens into complete phrases"""
#         while True:
#             user_prompt = await self.transcript_queue.get()
#             logger.info(f"[BEHAVIOR] Forwarding prompt to LLM: '{user_prompt}'")
            
#             try:
#                 response_stream = await self.client.chat.completions(
#                     model="sarvam-30b",
#                     messages=[
#                         {"role": "system", "content": "You are an instant voice assistant. Answer concisely, short, and strictly in English."},
#                         {"role": "user", "content": user_prompt}
#                     ],
#                     stream=True
#                 )
                
#                 full_response = ""
#                 async for chunk in response_stream:
#                     if chunk.choices and chunk.choices[0].delta.content:
#                         token = chunk.choices[0].delta.content
#                         full_response += token
                
#                 full_response = full_response.strip()
#                 if full_response:
#                     logger.info(f"[BEHAVIOR] LLM Complete Generation: '{full_response}'")
#                     await self.response_text_queue.put(full_response)
                    
#             except Exception as e:
#                 logger.error(f"Error in LLM Engine: {e}")
#             finally:
#                 self.transcript_queue.task_done()

#     async def run_tts_pipeline(self):
#         """Task 3: Takes complete sentences and handles the TTS WebSocket lifespan flawlessly"""
#         while True:
#             text_to_speak = await self.response_text_queue.get()
#             logger.info(f"[BEHAVIOR] Synthesizing turn: '{text_to_speak}'")
            
#             try:
#                 # Open an independent WebSocket transaction block exclusively for this text sequence
#                 async with self.client.text_to_speech_streaming.connect(
#                     model="bulbul:v3",
#                     send_completion_event=True
#                 ) as ws:
#                     await ws.configure(target_language_code="en-IN", speaker="shubh")
                    
#                     mp3_buffer = bytearray()
                    
#                     # Feed the full text block to the socket safely
#                     await ws.convert(text_to_speak)
#                     await ws.flush() 
                    
#                     # Read all returned audio frames sequentially until the completion event
#                     async for msg in ws:
#                         if isinstance(msg, AudioOutput) and msg.data.audio:
#                             mp3_buffer.extend(base64.b64decode(msg.data.audio))
#                         elif getattr(msg, "type", "") == "completion":
#                             break
#                         else:
#                             break
                    
#                     # Play the clean, aggregated audio stream
#                     if mp3_buffer:
#                         try:
#                             decoded_sound = miniaudio.decode(bytes(mp3_buffer))
#                             speaker = self.p.open(
#                                 format=pyaudio.paInt16,
#                                 channels=decoded_sound.nchannels,
#                                 rate=decoded_sound.sample_rate,
#                                 output=True
#                             )
#                             raw_pcm_bytes = decoded_sound.samples.tobytes()
                            
#                             chunk_size = 4096
#                             for i in range(0, len(raw_pcm_bytes), chunk_size):
#                                 speaker.write(raw_pcm_bytes[i:i+chunk_size])
                                
#                             speaker.stop_stream()
#                             speaker.close()
#                         except Exception as decode_err:
#                             logger.error(f"Audio playback rendering failed: {decode_err}")
                            
#                     logger.info("[BEHAVIOR] Conversation turn playback finalized cleanly.")
                    
#             except Exception as e:
#                 logger.error(f"Error inside TTS Stream Instance wrapper: {e}")
#             finally:
#                 self.response_text_queue.task_done()

#     async def start(self):
#         """Orchestrates all three streaming pipeline workers concurrently"""
#         await asyncio.gather(
#             self.run_stt_pipeline(),
#             self.run_llm_pipeline(),
#             self.run_tts_pipeline()
#         )

# if __name__ == "__main__":
#     agent = SarvamE2EAgent()
#     try:
#         asyncio.run(agent.start())
#     except KeyboardInterrupt:
#         logger.warning("Voice Agent shutdown clean.")

import asyncio
import base64
import audioop
import os
import sys
import miniaudio
from loguru import logger
from sarvamai import AsyncSarvamAI, AudioOutput

logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:HH:mm:ss.SSS}</green> | <level>{level: <7}</level> | <cyan>{message}</cyan>"
)

API_KEY = os.getenv("SARVAM_API_KEY")
if not API_KEY:
    logger.critical("CRITICAL: Set your SARVAM_API_KEY environment variable first!")
    sys.exit(1)

# Twilio Media Streams send/expect 8kHz mu-law audio.
TWILIO_RATE = 8000
STT_RATE = 16000


class SarvamE2EAgent:
    """
    One instance of this class = one phone call.
    Audio comes IN via `process_audio_chunk()` (called from the Twilio
    websocket handler) and goes OUT via the `send_audio_callback` you
    pass into __init__ (also writes back to the Twilio websocket).
    """

    def __init__(self, send_audio_callback):
        self.client = AsyncSarvamAI(api_subscription_key=API_KEY)
        self.transcript_queue = asyncio.Queue()
        self.response_text_queue = asyncio.Queue()
        self.audio_in_queue = asyncio.Queue()
        self.send_audio_callback = send_audio_callback  # async fn(bytes_mulaw_8k) -> None
        self.stt_ws = None
        self._stopped = False
        self._mulaw_state = None  # audioop ratecv state for upsampling
        self._pcm_state = None    # audioop ratecv state for downsampling

    # -----------------------------------------------------------
    # Called by server.py for every inbound Twilio "media" event
    # -----------------------------------------------------------
    async def process_audio_chunk(self, mulaw_bytes: bytes):
        await self.audio_in_queue.put(mulaw_bytes)

    def stop(self):
        self._stopped = True
        self.audio_in_queue.put_nowait(None)  # unblock the feeder loop

    # -----------------------------------------------------------
    # Task 1: STT — receives mu-law 8k from Twilio, upsamples to
    # pcm16 16k, streams to Sarvam STT, reads transcripts back.
    # -----------------------------------------------------------
    async def run_stt_pipeline(self):
        try:
            async with self.client.speech_to_text_streaming.connect(
                model="saaras:v3",
                mode="translate",
                language_code="unknown",
                sample_rate=STT_RATE,
                input_audio_codec="pcm_s16le",
            ) as ws:
                self.stt_ws = ws
                logger.info("[BEHAVIOR] STT Stream Connected.")

                async def audio_feeder():
                    while not self._stopped:
                        chunk = await self.audio_in_queue.get()
                        if chunk is None:
                            break
                        try:
                            pcm16_8k = audioop.ulaw2lin(chunk, 2)
                            pcm16_16k, self._mulaw_state = audioop.ratecv(
                                pcm16_8k, 2, 1, TWILIO_RATE, STT_RATE, self._mulaw_state
                            )
                            b64_audio = base64.b64encode(pcm16_16k).decode("utf-8")
                            await ws.transcribe(audio=b64_audio, encoding="audio/wav")
                        except Exception as e:
                            logger.error(f"Error feeding audio to STT: {e}")

                async def transcript_poller():
                    async for response in ws:
                        if hasattr(response, "data") and response.data.transcript:
                            text = response.data.transcript.strip()
                            if text:
                                logger.info(f"[BEHAVIOR] Captured Transcript: '{text}'")
                                if getattr(response.data, "is_final", True):
                                    await self.transcript_queue.put(text)

                await asyncio.gather(audio_feeder(), transcript_poller())
        except Exception as e:
            logger.error(f"Error in STT Execution Engine: {e}")

    # -----------------------------------------------------------
    # Task 2: LLM
    # -----------------------------------------------------------
    async def run_llm_pipeline(self):
        while not self._stopped:
            user_prompt = await self.transcript_queue.get()
            logger.info(f"[BEHAVIOR] Forwarding prompt to LLM: '{user_prompt}'")
            try:
                response_stream = await self.client.chat.completions(
                    model="sarvam-30b",
                    messages=[
                        {"role": "system", "content": "You are an instant voice assistant. Answer concisely and shortly. Respond in the same language the user speaks."},
                        {"role": "user", "content": user_prompt}
                    ],
                    stream=True
                )

                full_response = ""
                async for chunk in response_stream:
                    if chunk.choices and chunk.choices[0].delta.content:
                        full_response += chunk.choices[0].delta.content

                full_response = full_response.strip()
                if full_response:
                    logger.info(f"[BEHAVIOR] LLM Complete Generation: '{full_response}'")
                    await self.response_text_queue.put(full_response)

            except Exception as e:
                logger.error(f"Error in LLM Engine: {e}")
            finally:
                self.transcript_queue.task_done()

    # -----------------------------------------------------------
    # Task 3: TTS — synthesizes reply, downsamples to mu-law 8k,
    # sends back to Twilio via send_audio_callback (NOT local speakers).
    # -----------------------------------------------------------
    async def run_tts_pipeline(self):
        while not self._stopped:
            text_to_speak = await self.response_text_queue.get()
            logger.info(f"[BEHAVIOR] Synthesizing turn: '{text_to_speak}'")
            try:
                async with self.client.text_to_speech_streaming.connect(
                    model="bulbul:v3",
                    send_completion_event=True
                ) as ws:
                    await ws.configure(target_language_code="en-IN", speaker="shubh")

                    pcm_buffer = bytearray()

                    await ws.convert(text_to_speak)
                    await ws.flush()

                    async def drain():
                        async for msg in ws:
                            if isinstance(msg, AudioOutput) and msg.data.audio:
                                pcm_buffer.extend(base64.b64decode(msg.data.audio))
                            else:
                                # Any non-audio message (completion, error, etc.)
                                # ends this turn — don't gamble on matching
                                # an exact .type string that may not exist.
                                logger.info(f"[BEHAVIOR] TTS stream signaled end: {msg}")
                                break

                    try:
                        await asyncio.wait_for(drain(), timeout=15)
                    except asyncio.TimeoutError:
                        logger.error("TTS stream timed out waiting for audio/completion — moving on.")

                    if pcm_buffer:
                        try:
                            decoded = miniaudio.decode(bytes(pcm_buffer))
                            await self._send_to_twilio(
                                decoded.samples.tobytes(),
                                src_rate=decoded.sample_rate,
                                channels=decoded.nchannels,
                            )
                        except Exception as decode_err:
                            logger.error(f"TTS audio decode failed: {decode_err}")

                    logger.info("[BEHAVIOR] Conversation turn playback finalized cleanly.")

            except Exception as e:
                logger.error(f"Error inside TTS Stream Instance wrapper: {e}")
            finally:
                self.response_text_queue.task_done()

    async def _send_to_twilio(self, pcm16_bytes: bytes, src_rate: int = 16000, channels: int = 1):
        """Downsample whatever Sarvam TTS gave us to 8kHz mono mu-law and
        stream it back to Twilio in small chunks via the callback."""
        try:
            if channels == 2:
                pcm16_bytes = audioop.tomono(pcm16_bytes, 2, 0.5, 0.5)

            pcm16_8k, self._pcm_state = audioop.ratecv(
                pcm16_bytes, 2, 1, src_rate, TWILIO_RATE, self._pcm_state
            )
            mulaw_8k = audioop.lin2ulaw(pcm16_8k, 2)

            chunk_size = 320  # 40ms @ 8kHz mu-law
            for i in range(0, len(mulaw_8k), chunk_size):
                await self.send_audio_callback(mulaw_8k[i:i + chunk_size])
                await asyncio.sleep(0.02)
        except Exception as e:
            logger.error(f"Error converting/sending TTS audio to Twilio: {e}")

    async def start(self):
        """Runs all three pipelines concurrently for the lifetime of one call."""
        await asyncio.gather(
            self.run_stt_pipeline(),
            self.run_llm_pipeline(),
            self.run_tts_pipeline(),
            return_exceptions=True,
        )