"""User-adjustable defaults for the desktop buddy."""

from pathlib import Path

APP_NAME = "Umaru Buddy"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
IMAGE_DIR = PROJECT_ROOT / "Images"
DEFAULT_POSE = IMAGE_DIR / "001.png"

# Screen placement and appearance.
BUDDY_WIDTH = 190
BUDDY_HEIGHT = 230
BOTTOM_MARGIN = 8
RIGHT_MARGIN = 24
JITTER_INTERVAL_MS = 9_000
JITTER_PIXELS = 2
IDLE_AFTER_SECONDS = 180

# Gentle local reminders; set an interval to 0 to disable it.
HYDRATION_INTERVAL_MINUTES = 60
SNACK_INTERVAL_MINUTES = 180
LOW_BATTERY_PERCENT = 20
REMINDER_CHECK_INTERVAL_MS = 60_000

# API settings are read only from the process environment.
AI_PROVIDER_ENV = "UMARU_AI_PROVIDER"  # gemini or groq
GEMINI_KEY_ENV = "GEMINI_API_KEY"
GROQ_KEY_ENV = "GROQ_API_KEY"
GEMINI_MODEL_ENV = "GEMINI_MODEL"
GROQ_MODEL_ENV = "GROQ_MODEL"
DEFAULT_GEMINI_MODEL = "gemini-2.0-flash"
DEFAULT_GROQ_MODEL = "llama-3.3-70b-versatile"
PERSONA_PROMPT = (
    "You are a warm, playful, concise desktop buddy inspired by Umaru-chan. "
    "Reply in friendly Hinglish or English, keep answers useful and brief, "
    "and never claim to control the computer or know private information."
)
