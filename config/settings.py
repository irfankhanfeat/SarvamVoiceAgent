from dotenv import load_dotenv
from pathlib import Path
import os
import sys

# 1. FIND THE CORRECT ROOT AND LOAD THE .ENV FILE
CURRENT_DIR = Path(__file__).resolve().parent
PARENT_DIR = CURRENT_DIR.parent

# Check the current directory first, then check the parent directory
if (CURRENT_DIR / ".env").exists():
    load_dotenv(dotenv_path=CURRENT_DIR / ".env")
else:
    load_dotenv(dotenv_path=PARENT_DIR / ".env")

from loguru import logger

# Base System Directories for logs
LOG_DIR = CURRENT_DIR / "logs" if (CURRENT_DIR / ".env").exists() else PARENT_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)

# Securely pull API Configuration values from environment (.env) contexts
SARVAM_API_KEY = os.getenv("SARVAM_API_KEY")
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER")
NGROK_DOMAIN = os.getenv("NGROK_DOMAIN")

# Validate required variables
if not SARVAM_API_KEY:
    logger.critical(f"CRITICAL CONFIGURATION ERROR: 'SARVAM_API_KEY' is missing in your environment profile! Checked: {CURRENT_DIR} and {PARENT_DIR}")
    sys.exit(1)

# Audio Standards (Optimized high-fidelity configuration for Browser Stream channels)
FORMAT = 16  
CHANNELS = 1 
RATE = 16000 
CHUNK = 1024 

# Model Routing Parameters
LLM_MODEL = "sarvam-30b"
TTS_VOICE = "bulbul:v3"
DEFAULT_LANGUAGE_CODE = "en-IN"

# Loguru configuration
logger.remove()
logger.add(
    sys.stdout, 
    format="<green>{time:HH:mm:ss.SSS}</green> | <level>{level: <8}</level> | <cyan>{message}</cyan>", 
    level="INFO"
)

logger.info("System configuration and .env profiles loaded smoothly.")