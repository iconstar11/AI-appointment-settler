"""
config.py — Central settings for AI Appointment Setter.
All env vars and tuneable constants live here.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# ── Twilio ────────────────────────────────────────────────────────────────────
TWILIO_ACCOUNT_SID   = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN    = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER  = os.getenv("TWILIO_PHONE_NUMBER")
OWNER_PHONE_NUMBER   = os.getenv("OWNER_PHONE_NUMBER")   # You get notified here

# ── OpenAI ────────────────────────────────────────────────────────────────────
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# ── HubSpot ───────────────────────────────────────────────────────────────────
HUBSPOT_API_KEY = os.getenv("HUBSPOT_API_KEY")

# ── Google Calendar ───────────────────────────────────────────────────────────
GOOGLE_CALENDAR_ID       = os.getenv("GOOGLE_CALENDAR_ID", "primary")
GOOGLE_CREDENTIALS_FILE  = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")

# ── Booking settings ──────────────────────────────────────────────────────────
CALENDAR_BOOKING_LINK    = os.getenv("CALENDAR_BOOKING_LINK", "https://calendly.com/your-link")
BOOKING_HOURS_AHEAD      = 24    # Don't show slots sooner than this
BOOKING_DAYS_AHEAD       = 7     # Don't show slots further than this
SLOT_DURATION_MINUTES    = 30

# ── Qualification ─────────────────────────────────────────────────────────────
# Minimum score (out of 3) to consider a lead qualified
MIN_QUALIFY_SCORE = 2

# The 3 qualifying questions sent via SMS.
# Swap these out per industry without touching any other file.
QUALIFYING_QUESTIONS = [
    {
        "id": "pain",
        "question": (
            "Hi {name}! 👋 Quick question — what's your biggest challenge right now "
            "when it comes to getting new clients or bookings?"
        ),
    },
    {
        "id": "budget",
        "question": (
            "Got it, thanks for sharing! To make sure we're a good fit — "
            "roughly what's your monthly budget for solving this? "
            "(e.g. under $500 / $500–$2k / $2k+)"
        ),
    },
    {
        "id": "authority",
        "question": (
            "Perfect — last one! Are you the main decision-maker, "
            "or would anyone else need to be involved in moving forward?"
        ),
    },
]