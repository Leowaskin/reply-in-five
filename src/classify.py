"""Classify an incoming brand email into one inbox category."""

import json
import os

CATEGORIES = [
    "new_deal",      # first outreach with an offer
    "negotiation",   # counter-offer / terms discussion on an existing deal
    "follow_up",     # brand checking in, no new terms
    "needs_info",    # brand asks the creator for info (rates, stats, address)
    "contract",      # contract / paperwork / payment stage
    "spam",          # irrelevant or scam
]

CLASSIFY_PROMPT = """You triage a content creator's brand inbox.
Classify the email below into exactly one category:
{categories}

- new_deal: first outreach proposing a collaboration
- negotiation: discusses or counters terms of a deal already on the table
- follow_up: a nudge/check-in with no new terms
- needs_info: asks the creator for information (media kit, rates, stats)
- contract: contract, invoice, payment, or shipping paperwork stage
- spam: irrelevant, mass-blast, or scam

Respond with ONLY a JSON object: {{"category": "<one category>", "confidence": <0.0-1.0>}}

Email:
\"\"\"
{email_text}
\"\"\"
"""


def _call_gemini(prompt: str) -> str:
    from google import genai

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    return response.text


def classify_email(email_text: str) -> dict:
    """Return {"category": ..., "confidence": ...} for one email."""
    prompt = CLASSIFY_PROMPT.format(
        categories=", ".join(CATEGORIES), email_text=email_text
    )
    raw = _call_gemini(prompt)
    result = json.loads(raw.strip().strip("`").removeprefix("json").strip())
    category = result.get("category", "new_deal")
    if category not in CATEGORIES:
        category = "new_deal"
    return {"category": category, "confidence": float(result.get("confidence", 0.5))}
