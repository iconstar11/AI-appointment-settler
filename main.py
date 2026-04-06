"""
main.py — CLI entry point for the AI Appointment Setter MVP.

Usage examples:
  python main.py add-lead --name "Jane Doe" --email "jane@acme.com" --phone "+12125551234"
  python main.py list-leads
  python main.py server
  python main.py test-qualify
"""
import argparse
import sys


# ── Commands ──────────────────────────────────────────────────────────────────

def cmd_add_lead(args):
    from lead_intake import add_new_lead
    add_new_lead(args.name, args.email, args.phone)


def cmd_list_leads(args):
    from state_manager import list_all_leads

    leads = list_all_leads()
    if not leads:
        print("\nNo leads yet. Add one with:  python main.py add-lead ...\n")
        return

    # Header
    print(f"\n{'NAME':<22} {'PHONE':<16} {'STEP':<6} {'QUALIFIED':<14} {'SCORE'}")
    print("─" * 70)

    for lead in sorted(leads, key=lambda l: l["created_at"], reverse=True):
        q = lead.get("qualified")
        q_display = "✅ Yes" if q is True else ("❌ No" if q is False else "⏳ Pending")
        step_display = {
            0: "Intake",
            1: "→ Q1",
            2: "→ Q2",
            3: "→ Q3",
            4: "Done",
        }.get(lead["step"], str(lead["step"]))

        print(
            f"{lead['name']:<22} "
            f"{lead['phone']:<16} "
            f"{step_display:<6} "
            f"{q_display:<14} "
            f"{lead.get('score', 0)}/3"
        )
    print()


def cmd_server(args):
    """Start the Twilio webhook Flask server."""
    from webhook_server import app
    print("\n🚀  Starting webhook server on http://localhost:5000")
    print("💡  In another terminal run:   ngrok http 5000")
    print("📋  Then paste the ngrok URL into Twilio → Phone Numbers → Messaging Webhook\n")
    app.run(debug=True, port=5000)


def cmd_test_qualify(args):
    """Test the qualification engine end-to-end with mock answers."""
    from qualification import qualify_lead

    sample = {
        "pain":      "We don't have a consistent way to get new bookings. Some months we're slammed, others are dead quiet and it's stressful.",
        "budget":    "Probably around $1,000 to $2,000 a month if it actually works.",
        "authority": "Yes — I'm the owner, it's just me running the business.",
    }

    print("\n🧪  Running test qualification...\n")
    for q, a in sample.items():
        print(f"  {q.upper()}: {a}")

    print("\n  🤖 Calling OpenAI...\n")
    result = qualify_lead(sample)

    print(f"  Result: {'✅ QUALIFIED' if result['qualified'] else '❌ NOT QUALIFIED'}")
    print(f"  Score:  {result['score']}/{result['max_score']}\n")
    print(result["summary"])


# ── CLI wiring ────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="AI Appointment Setter — MVP CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            '  python main.py add-lead --name "Jane Smith" --email "jane@co.com" --phone "+12125551234"\n'
            "  python main.py list-leads\n"
            "  python main.py server\n"
            "  python main.py test-qualify\n"
        ),
    )

    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    # add-lead
    p_add = sub.add_parser("add-lead", help="Add a new lead and kick off SMS qualification")
    p_add.add_argument("--name",  required=True, help="Lead full name")
    p_add.add_argument("--email", required=True, help="Lead email address")
    p_add.add_argument("--phone", required=True, help="Lead phone e.g. +12125551234")

    # list-leads
    sub.add_parser("list-leads", help="Show all leads and their pipeline status")

    # server
    sub.add_parser("server", help="Start the Twilio SMS webhook server (Flask)")

    # test-qualify
    sub.add_parser("test-qualify", help="Run a sample lead through the AI qualification engine")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    dispatch = {
        "add-lead":     cmd_add_lead,
        "list-leads":   cmd_list_leads,
        "server":       cmd_server,
        "test-qualify": cmd_test_qualify,
    }
    dispatch[args.command](args)


if __name__ == "__main__":
    main()