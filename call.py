from dotenv import load_dotenv
import os
from twilio.rest import Client
from sarvamai import AsyncSarvamAI


load_dotenv()

API_KEY = os.getenv('SARVAM_API_KEY')
client = AsyncSarvamAI(api_subscription_key=API_KEY)

TWILIO_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH = os.getenv('TWILIO_AUTH_TOKEN')
# TWILIO_NUMBER = "+1xxxx"
# TO_NUMBER = "+91xxxxxxxxxx"

twilio_client = Client(TWILIO_SID, TWILIO_AUTH)

# -----------------------------
# 1. OUTBOUND CALL TRIGGER
# -----------------------------

call = twilio_client.calls.create(
    to="+919209702658",
    from_="+18604074856",
    url="https://revise-squiggly-resilient.ngrok-free.dev/voice"
)
        
print("status: calling,  sid: ", call.sid)

