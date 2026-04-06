"""
qualification.py — AI-powered lead qualification engine.

Uses GPT-4o-mini to parse free-form SMS answers and score each
of the 3 qualifying dimensions: pain, budget, authority.

Output is a structured dict that drives the booking flow.
"""
import json
from openai import OpenAI
from config import OPENAI_API_KEY, MIN_QUALIFY_SCORE

client = OpenAI(api_key=OPENAI_API_KEY)


# ── Individual answer analyzers ───────────────────────────────────────────────

def _call_gpt(prompt: str) -> dict:
    """Call GPT-4o-mini and parse JSON response."""
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )
    raw = response.choices[0].message.content.strip()
    # Strip markdown fences if model adds them
    raw = raw.replace("```json", "").replace("```", "").strip()
    return json.loads(raw)


def analyze_pain(answer: str) -> dict:
    """
    Score whether the lead has a real, specific pain point.
    Returns {"score": 0|1, "reason": str, "extracted": str}
    """
    prompt = f"""You are a sales qualification assistant.

The prospect was asked: "What's your biggest challenge right now when it comes to getting new clients or bookings?"
Their answer: "{answer}"

Does this answer show a SPECIFIC, REAL pain that an appointment-setting service could help with?

Respond ONLY with valid JSON — no preamble, no markdown:
{{"score": 1, "reason": "one-sentence reason", "extracted": "brief pain summary"}}

Score 1 if: they mention specific struggles (inconsistent leads, too busy to follow up, slow months, unreliable referrals, etc.)
Score 0 if: vague, "nothing really", "we're fine", or no real problem stated."""

    result = _call_gpt(prompt)
    return {"score": result["score"], "reason": result["reason"], "extracted": result["extracted"]}


def analyze_budget(answer: str) -> dict:
    """
    Score whether the lead has $500+/month budget.
    Returns {"score": 0|1, "reason": str, "extracted": str}
    """
    prompt = f"""You are a sales qualification assistant.

The prospect was asked: "What's your monthly budget for solving this? (e.g. under $500 / $500–$2k / $2k+)"
Their answer: "{answer}"

Does this person have a budget of $500 or more per month?

Respond ONLY with valid JSON — no preamble, no markdown:
{{"score": 1, "reason": "one-sentence reason", "extracted": "their budget in plain words"}}

Score 1 if: budget is $500+/month, they're "flexible", "willing to invest", or open about spending
Score 0 if: budget is clearly under $500, they say "free", "cheap", "no money", or refuse to answer."""

    result = _call_gpt(prompt)
    return {"score": result["score"], "reason": result["reason"], "extracted": result["extracted"]}


def analyze_authority(answer: str) -> dict:
    """
    Score whether the lead can make a buying decision.
    Returns {"score": 0|1, "reason": str, "extracted": str}
    """
    prompt = f"""You are a sales qualification assistant.

The prospect was asked: "Are you the main decision-maker, or would anyone else need to be involved?"
Their answer: "{answer}"

Does this person have meaningful authority to make a purchasing decision?

Respond ONLY with valid JSON — no preamble, no markdown:
{{"score": 1, "reason": "one-sentence reason", "extracted": "their role/authority"}}

Score 1 if: owner, founder, CEO, sole decision-maker, or strong influence even with others involved
Score 0 if: clearly no authority, junior employee, needs board/committee approval with no influence."""

    result = _call_gpt(prompt)
    return {"score": result["score"], "reason": result["reason"], "extracted": result["extracted"]}


# ── Main qualification function ───────────────────────────────────────────────

def qualify_lead(answers: dict) -> dict:
    """
    Run all three qualification checks and return a full result.

    Args:
        answers: {"pain": "...", "budget": "...", "authority": "..."}

    Returns:
        {
            "qualified": bool,
            "score": int,        # 0–3
            "max_score": 3,
            "breakdown": {...},
            "summary": str       # Human-readable, saved to HubSpot
        }
    """
    analyzers = {
        "pain":      analyze_pain,
        "budget":    analyze_budget,
        "authority": analyze_authority,
    }

    breakdown = {}
    total_score = 0

    for key, fn in analyzers.items():
        if key in answers:
            result = fn(answers[key])
            breakdown[key] = result
            total_score += result["score"]

    qualified = total_score >= MIN_QUALIFY_SCORE

    return {
        "qualified": qualified,
        "score": total_score,
        "max_score": 3,
        "breakdown": breakdown,
        "summary": _build_summary(answers, breakdown, qualified, total_score),
    }


def _build_summary(answers: dict, breakdown: dict, qualified: bool, score: int) -> str:
    """Build a CRM-friendly qualification report."""
    lines = ["=== AI Qualification Report ===\n"]

    labels = {"pain": "Pain Point", "budget": "Budget", "authority": "Authority"}

    for key, label in labels.items():
        if key in breakdown:
            b = breakdown[key]
            icon = "✅" if b["score"] == 1 else "❌"
            lines.append(f"{icon} {label}: {b['reason']}")
            lines.append(f"   Answer: {answers.get(key, '')[:120]}")
            lines.append(f"   Extracted: {b['extracted']}\n")

    lines.append(f"Score: {score}/3")
    lines.append(f"Result: {'QUALIFIED ✅' if qualified else 'NOT QUALIFIED ❌'}")
    return "\n".join(lines)