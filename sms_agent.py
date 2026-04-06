"""
sms_agent.py — Twilio SMS layer.

All outbound SMS messages go through here.
Edit the message copy without touching any logic elsewhere.
"""
from twilio.rest import Client
from config import (
    TWILIO_ACCOUNT_SID,
    TWILIO_AUTH_TOKEN,
    TWILIO_PHONE_NUMBER,
    OWNER_PHONE_NUMBER,
    QUALIFYING_QUESTIONS,
    CALENDAR_BOOKING_LINK,
)

_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)


# ── Core send ─────────────────────────────────────────────────────────────────

def send_sms(to: str, message: str) -> str:
    """Send an SMS via Twilio. Returns message SID."""
    msg = _client.messages.create(
        body=message,
        from_=TWILIO_PHONE_NUMBER,
        to=to,
    )
    print(f"  📤 SMS → {to}: {message[:60]}{'...' if len(message) > 60 else ''}")
    return msg.sid


# ── Qualifying conversation ───────────────────────────────────────────────────

def send_q1(phone: str, name: str) -> str:
    """Send qualifying question 1 (pain point)."""
    first = name.split()[0]
    text = QUALIFYING_QUESTIONS[0]["question"].format(name=first)
    return send_sms(phone, text)


def send_q2(phone: str) -> str:
    """Send qualifying question 2 (budget)."""
    return send_sms(phone, QUALIFYING_QUESTIONS[1]["question"])


def send_q3(phone: str) -> str:
    """Send qualifying question 3 (decision authority)."""
    return send_sms(phone, QUALIFYING_QUESTIONS[2]["question"])


# ── Outcome messages ──────────────────────────────────────────────────────────

def send_qualified_message(phone: str, name: str, slots: list[dict]) -> str:
    """
    Send booking invitation to a qualified lead.
    slots = [{"label": "Monday, Jan 6 at 2:00 PM"}, ...]
    """
    first = name.split()[0]
    slot_lines = "\n".join(f"  • {s['label']}" for s in slots[:3])

    message = (
        f"Fantastic, {first}! Based on what you've shared, I think we can genuinely help 🎉\n\n"
        f"Here are 3 open slots for a free 30-min discovery call:\n\n"
        f"{slot_lines}\n\n"
        f"👉 Book here: {CALENDAR_BOOKING_LINK}\n\n"
        f"Or just reply with your preferred time and I'll lock it in!"
    )
    return send_sms(phone, message)


def send_unqualified_message(phone: str, name: str) -> str:
    """Send a warm, professional message to a lead that didn't qualify."""
    first = name.split()[0]
    message = (
        f"Thanks so much for your time, {first}! 🙏\n\n"
        f"Based on what you've shared, I don't think we're the best fit right now — "
        f"but I'll keep your details on file.\n\n"
        f"If your situation changes, don't hesitate to reach back out. Wishing you all the best!"
    )
    return send_sms(phone, message)


def send_booking_reminder(phone: str) -> str:
    """Gentle nudge if a qualified lead hasn't booked yet."""
    message = (
        f"Hey! Just a quick nudge — did you get a chance to grab a time? 😊\n"
        f"👉 {CALENDAR_BOOKING_LINK}"
    )
    return send_sms(phone, message)


# ── Owner notifications ───────────────────────────────────────────────────────

def notify_owner(name: str, phone: str, qualified: bool, score: int) -> str:
    """SMS the owner with a lead outcome alert."""
    status = "✅ QUALIFIED" if qualified else "❌ Not qualified"
    message = (
        f"[AI Setter] {status}\n"
        f"Lead: {name}\n"
        f"Phone: {phone}\n"
        f"Score: {score}/3\n"
        f"{'→ Check HubSpot & follow up!' if qualified else '→ Logged in HubSpot.'}"
    )
    return send_sms(OWNER_PHONE_NUMBER, message)