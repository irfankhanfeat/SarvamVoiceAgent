# Sarvam AI Voice Call Agent

An AI-powered voice agent that handles real phone calls via Twilio. When someone calls your Twilio number, the agent listens, transcribes speech using Sarvam STT, generates a reply via Sarvam LLM, and speaks the response back using Sarvam TTS — all in real time.

```
Caller's phone
    │
    ▼
Twilio (receives call)
    │  mu-law 8kHz audio (websocket)
    ▼
server.py  ──►  main.py STT pipeline  ──►  Sarvam saaras:v3
                main.py LLM pipeline  ──►  Sarvam sarvam-30b
                main.py TTS pipeline  ──►  Sarvam bulbul:v3
    │
    ▼
Caller hears the reply
```

---

## Prerequisites

- Python 3.10 – 3.12 (3.13+ is not recommended — `audioop` was removed)
- A [Sarvam AI](https://sarvam.ai) account with an API key
- A [Twilio](https://twilio.com) account with a phone number that can make/receive calls
- [ngrok](https://ngrok.com) (to expose your local server to Twilio)

---

## Installation

**1. Clone or copy the project files**

```
call.py
main.py
server.py
.env
```

**2. Create and activate a virtual environment**

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
```

**3. Install dependencies**

```bash
pip install fastapi uvicorn python-dotenv twilio sarvamai miniaudio pyaudio audioop-lts
```

> `audioop-lts` is needed on Python 3.13+. On 3.12 and below it is a no-op safe to include anyway.

**4. Create a `.env` file** in the project root:

```env
SARVAM_API_KEY=your_sarvam_api_key_here
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=your_twilio_auth_token_here
```

---

## Running the Agent

### Step 1 — Start ngrok

Twilio needs a public HTTPS URL to reach your local server. Start ngrok on the same port as uvicorn:

```bash
ngrok http 8000
```

Copy the forwarding URL, e.g. `https://revise-squiggly-resilient.ngrok-free.dev`

> ⚠️ Free ngrok URLs change every time you restart ngrok. Update `PUBLIC_HOST` in both `server.py` and `call.py` whenever this happens.

### Step 2 — Update PUBLIC_HOST

In **`server.py`** and **`call.py`**, set `PUBLIC_HOST` to your current ngrok hostname (no `https://` prefix):

```python
PUBLIC_HOST = "revise-squiggly-resilient.ngrok-free.dev"
```

### Step 3 — Start the FastAPI server

```bash
uvicorn server:app --host 0.0.0.0 --port 8000
```

You should see:

```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete.
```

### Step 4 — Trigger an outbound call

In a second terminal (with the virtualenv active and `.env` loaded):

```bash
python call.py
```

You'll see:

```
status: calling,  sid: CAxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

Your phone will ring within a few seconds. When you answer, the agent is live.

---

## What to Expect in the Logs

```
11:39:02  INFO    [BEHAVIOR] STT Stream Connected.
11:39:05  INFO    [BEHAVIOR] Captured Transcript: 'Hello'
11:39:05  INFO    [BEHAVIOR] Forwarding prompt to LLM: 'Hello'
11:39:06  INFO    [BEHAVIOR] LLM Complete Generation: 'Hello! How can I help you?'
11:39:06  INFO    [BEHAVIOR] Synthesizing turn: 'Hello! How can I help you?'
11:39:07  INFO    [BEHAVIOR] TTS stream signaled end: ...
11:39:07  INFO    [BEHAVIOR] Conversation turn playback finalized cleanly.
```

---

## File Overview

| File | Purpose |
|---|---|
| `call.py` | Triggers an outbound call via Twilio REST API |
| `server.py` | FastAPI server — handles Twilio webhook and media websocket |
| `main.py` | `SarvamE2EAgent` class — STT → LLM → TTS pipelines |
| `.env` | API keys and credentials (never commit this) |

---

## Changing the Phone Numbers

In `call.py`:

```python
call = twilio_client.calls.create(
    to="+919209702658",    # number to call
    from_="+18604074856",  # your Twilio number
    url=f"https://{PUBLIC_HOST}/voice"
)
```

---

## Customising the Agent

**Change the language or voice** — in `main.py`, `run_tts_pipeline`:

```python
await ws.configure(target_language_code="en-IN", speaker="shubh")
```

**Change the system prompt** — in `main.py`, `run_llm_pipeline`:

```python
{"role": "system", "content": "You are a helpful customer support agent for Acme Corp..."}
```

**Change the STT language** — in `main.py`, `run_stt_pipeline`:

```python
language_code="hi-IN"   # Hindi, or any language Sarvam supports
```

---

## Troubleshooting

**Call drops immediately with no agent connecting**
→ Check that `PUBLIC_HOST` in `server.py` matches your current ngrok URL and uses `wss://` for the media stream (this is handled automatically — do not change `server.py`'s stream line).

**STT connects but no transcript appears**
→ Speak clearly. There is a ~2s silence buffer before Sarvam emits a final transcript.

**LLM works but caller hears nothing**
→ Check logs for `"Conversation turn playback finalized cleanly."`. If it never prints, the TTS websocket is hanging — look for `"TTS stream timed out"` after 15 seconds and open an issue with the `TTS stream signaled end:` log line.

**`audioop` import error**
→ Run `pip install audioop-lts`. Do not `pip install audioop` — that package does not exist.

**ngrok tunnel not found / 502 errors**
→ Restart ngrok, copy the new URL, update `PUBLIC_HOST` in both files, restart uvicorn.
