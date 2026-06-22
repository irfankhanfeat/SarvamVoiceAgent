import asyncio
import base64
import os
import sys
import pyaudio
from sarvamai import AsyncSarvamAI

API_KEY = os.getenv("SARVAM_API_KEY")
if not API_KEY:
    print("CRITICAL: Set your SARVAM_API_KEY environment variable first!")
    sys.exit(1)

RATE = 16000
CHUNK = 1024

async def test_stt():
    client = AsyncSarvamAI(api_subscription_key=API_KEY)
    p = pyaudio.PyAudio()
    
    print("[1/3] Connecting to Sarvam STT Streaming WebSocket...")
    async with client.speech_to_text_streaming.connect(
        model="saaras:v3",
        mode="translate", # Automatically transcribes Indic variants to English text
        language_code="en-IN",
        sample_rate=RATE,
        input_audio_codec="pcm_s16le"
    ) as ws:
        print("[SUCCESS] Connected to Sarvam STT.")
        
        mic_stream = p.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=RATE,
            input=True,
            frames_per_buffer=CHUNK
        )
        print(">>> MICROPHONE ACTIVE. Speak continuously now...")

        # Task 1: Stream chunks out of the mic buffer up to Sarvam
        async def send_audio():
            try:
                while True:
                    data = await asyncio.to_thread(mic_stream.read, CHUNK, exception_on_overflow=False)
                    b64_audio = base64.b64encode(data).decode('utf-8')
                    await ws.transcribe(audio=b64_audio, encoding="audio/wav")
                    await asyncio.sleep(0.001)
            except asyncio.CancelledError:
                pass

        # Task 2: Listen for transcriptions coming down from Sarvam
        async def receive_transcripts():
            try:
                async for response in ws:
                    # Sarvam returns string results directly inside response fields
                    if hasattr(response, 'data') and response.data.transcript:
                        print(f"[STT Live Output]: {response.data.transcript}")
            except asyncio.CancelledError:
                pass

        send_task = asyncio.create_task(send_audio())
        recv_task = asyncio.create_task(receive_transcripts())
        
        await asyncio.gather(send_task, recv_task)

if __name__ == "__main__":
    try:
        asyncio.run(test_stt())
    except KeyboardInterrupt:
        print("\nExiting STT Test.")