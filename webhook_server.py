"""
webhook_server.py — Flask server that receives incoming SMS from Twilio.

Twilio POSTs to /sms each time a lead replies.
This handler reads the conversation step and drives the flow forward.

Run locally:  python webhook_server.py
Expose it:    ngrok http 5000
Set in Twilio console → Phone Numbers → Messaging → Webhook URL:
              https://<your-ngrok-id>.ngrok.io/sms
"""
import logging
from flask import Flask, request, Response
from twilio.twiml.messaging_response import MessagingResponse

from state_manager import get_lead_state, update_lead_state
from qualification  import qualify_lead
from sms_agent      import (
    send_q2,
    send_q3,
    send_qualified_message,
    send_unqualified_message,
    notify_owner,
    send_sms,
    CALENDAR_BOOKING_LINK,
)
from calendar_manager import get_available_slots
from crm_manager      import update_deal_stage, add_note, update_lead_status

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

app = Flask(__name__)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _empty_twiml() -> Response:
    """Return a 200 OK with empty TwiML (we send messages via API, not TwiML verbs)."""
    return Response(str(MessagingResponse()), mimetype="text/xml")


def _safe_hubspot_update(state: dict, qualified: bool, summary: str) -> None:
    """Update HubSpot — failures are logged but never crash the SMS flow."""
    contact_id = state.get("hubspot_contact_id")
    deal_id    = state.get("hubspot_deal_id")
    stage      = "qualified" if qualified else "unqualified"

    try:
        if contact_id:
            add_note(contact_id, summary)
            update_lead_status(contact_id, "QUALIFIED" if qualified else "UNQUALIFIED")
        if deal_id:
            update_deal_stage(deal_id, stage, summary)
    except Exception as exc:
        log.error(f"HubSpot update failed: {exc}")


# ── Webhook ───────────────────────────────────────────────────────────────────

@app.route("/sms", methods=["POST"])
def incoming_sms():
    from_number = request.form.get("From", "").strip()
    body        = request.form.get("Body", "").strip()

    log.info(f"📥  {from_number}: {body}")

    # Unknown lead — do nothing (avoid spam replies)
    state = get_lead_state(from_number)
    if not state:
        log.warning(f"Unknown number: {from_number}")
        return _empty_twiml()

    step = state["step"]
    name = state["name"]

    # ── Step 1: received answer to Q1 (pain) ─────────────────────────────────
    if step == 1:
        answers = {**state.get("answers", {}), "pain": body}
        update_lead_state(from_number, {"answers": answers, "step": 2})
        send_q2(from_number)

    # ── Step 2: received answer to Q2 (budget) ───────────────────────────────
    elif step == 2:
        answers = {**state.get("answers", {}), "budget": body}
        update_lead_state(from_number, {"answers": answers, "step": 3})
        send_q3(from_number)

    # ── Step 3: received answer to Q3 (authority) → qualify ──────────────────
    elif step == 3:
        answers = {**state.get("answers", {}), "authority": body}

        log.info(f"  🤖 Running AI qualification for {name}…")
        result    = qualify_lead(answers)
        qualified = result["qualified"]
        score     = result["score"]
        summary   = result["summary"]

        log.info(f"  {'✅ QUALIFIED' if qualified else '❌ NOT QUALIFIED'} — {score}/3")

        update_lead_state(from_number, {
            "answers": answers,
            "step": 4,
            "qualified": qualified,
            "score": score,
            "qualification_summary": summary,
        })

        # Update HubSpot (non-blocking)
        _safe_hubspot_update(state, qualified, summary)

        # Send outcome SMS
        if qualified:
            try:
                slots = get_available_slots(3)
                send_qualified_message(from_number, name, slots)
            except Exception as exc:
                log.error(f"Calendar error: {exc}")
                # Fallback: send booking link directly
                send_sms(
                    from_number,
                    f"Great news {name.split()[0]}! Let's find a time to chat 📅\n"
                    f"👉 {CALENDAR_BOOKING_LINK}",
                )
        else:
            send_unqualified_message(from_number, name)

        # Always notify you
        try:
            notify_owner(name, from_number, qualified, score)
        except Exception as exc:
            log.error(f"Owner notification failed: {exc}")

    # ── Step 4: conversation complete, handle follow-ups ─────────────────────
    elif step == 4:
        if state.get("qualified"):
            send_sms(from_number, f"Here's the link to grab a time 📅\n👉 {CALENDAR_BOOKING_LINK}")
        else:
            send_sms(from_number, "Thanks for reaching out! We'll be in touch if anything changes 🙏")

    else:
        log.warning(f"Unexpected step {step} for {from_number}")

    return _empty_twiml()


# ── Health check ──────────────────────────────────────────────────────────────

@app.route("/health", methods=["GET"])
def health():
    return {"status": "ok", "service": "AI Appointment Setter"}


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("\n🚀  Webhook server starting on http://localhost:5000")
    print("📋  Twilio webhook URL → http://localhost:5000/sms")
    print("💡  Expose with:  ngrok http 5000\n")
    app.run(debug=True, port=5000)