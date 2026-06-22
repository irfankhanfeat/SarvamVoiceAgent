import asyncio
import base64
import os
import sys
import pyaudio
import miniaudio
from sarvamai import AsyncSarvamAI, AudioOutput

API_KEY = os.getenv("SARVAM_API_KEY")
if not API_KEY:
    print("CRITICAL: Set your SARVAM_API_KEY environment variable first!")
    sys.exit(1)

async def test_tts():
    client = AsyncSarvamAI(api_subscription_key=API_KEY)
    
    # Accumulator to collect raw MP3 byte strings from the stream
    mp3_buffer = bytearray()
    
    print("[3/3] Connecting to Sarvam TTS Streaming Channel...")
    async with client.text_to_speech_streaming.connect(
        model="bulbul:v3",
        send_completion_event=True
    ) as ws:
        
        await ws.configure(
            target_language_code="en-IN", 
            speaker="shubh"
        )
        print("[SUCCESS] TTS Connected. Synthesizing phrase...")
        
        test_tokens = ["Hello ", "there! ", "This ", "is ", "a ", "live ", "test ", "of ", "Sarvam ", "TTS."]
        
        for token in test_tokens:
            print(f"Feeding token: {token}")
            await ws.convert(token)
            await asyncio.sleep(0.05) 
            
            try:
                msg = await asyncio.wait_for(ws.recv(), timeout=0.002)
                if isinstance(msg, AudioOutput) and msg.data.audio:
                    mp3_buffer.extend(base64.b64decode(msg.data.audio))
            except asyncio.TimeoutError:
                pass
                
        await ws.flush()
        print(">>> Finalizing download stream from Sarvam...")
        
        # Pull down every remaining packet from the socket connection
        async for msg in ws:
            if isinstance(msg, AudioOutput) and msg.data.audio:
                mp3_buffer.extend(base64.b64decode(msg.data.audio))
            elif getattr(msg, "type", "") == "completion":
                print("[INFO] Stream download complete.")
                break
            else:
                break

    # --- NATIVE DECODING & PLAYBACK SECTION ---
    print(">>> Decoding assembled MP3 buffer...")
    try:
        # Decode the complete, unbroken audio stream safely via miniaudio
        decoded_sound = miniaudio.decode(bytes(mp3_buffer))
        
        print(f"[AUDIO INFO] Format: {decoded_sound.sample_rate}Hz, Channels: {decoded_sound.nchannels}")
        
        # Initialize PyAudio output matching the exact specifications returned by the decoder
        p = pyaudio.PyAudio()
        speaker_stream = p.open(
            format=pyaudio.paInt16, 
            channels=decoded_sound.nchannels, 
            rate=decoded_sound.sample_rate, 
            output=True
        )
        
        print(">>> Speaking now...")
        # Extract the underlying sample buffer array and output it to hardware
        raw_pcm_bytes = decoded_sound.samples.tobytes()
        
        # Write to audio device in non-blocking chunk intervals
        chunk_size = 4096
        for i in range(0, len(raw_pcm_bytes), chunk_size):
            speaker_stream.write(raw_pcm_bytes[i:i+chunk_size])
            
        speaker_stream.stop_stream()
        speaker_stream.close()
        p.terminate()
        print("[SUCCESS] Audio playback finalized clearly.")
        
    except Exception as e:
        print(f"CRITICAL: Failed to decode or play audio stream: {e}")

if __name__ == "__main__":
    asyncio.run(test_tts())