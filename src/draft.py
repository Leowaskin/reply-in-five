"""Draft a reply to a brand email from its category + extracted terms."""

import json
import os

DRAFT_PROMPT = """You draft replies for a content creator's brand inbox.
Write a reply the creator could send in under five minutes.

Creator profile:
- Name: {creator_name}
- Niche: {niche}
- Rate card (USD): {rate_card}
- Voice: warm, professional, concise. Never desperate, never rude.

The email was classified as: {category}
Extracted deal terms (JSON): {terms}

Reply strategy by category:
- new_deal: thank them, react to the terms. If budget meets the rate card
  and nothing important is missing, accept warmly and propose next steps.
  If budget is below rate, counter politely with the rate card. If key info
  is missing (budget/deliverables/deadline/usage), ask for exactly that.
- negotiation: acknowledge their point, hold or move based on the rate card,
  keep it short.
- follow_up: brief, friendly status reply; restate the open question if any.
- needs_info: provide what's asked if it's in the profile; otherwise ask
  what format they need.
- contract: confirm receipt, flag anything unusual in usage/exclusivity.
- spam: no reply (return an empty draft).

Rules:
- Under 120 words. Plain text, no markdown.
- Never invent facts not in the profile or terms.
- Sign off with the creator's first name only.

Original email:
\"\"\"
{email_text}
\"\"\"

Respond with ONLY the reply text (empty string for spam).
"""


def _call_gemini(prompt: str) -> str:
    from google import genai

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    return response.text


def draft_reply(email_text: str, category: str, terms: dict, profile: dict) -> str:
    """Return a ready-to-send reply draft ('' for spam)."""
    if category == "spam":
        return ""
    prompt = DRAFT_PROMPT.format(
        creator_name=profile.get("name", "Alex"),
        niche=profile.get("niche", "lifestyle"),
        rate_card=json.dumps(profile.get("rate_card", {})),
        category=category,
        terms=json.dumps(terms),
        email_text=email_text,
    )
    return _call_gemini(prompt).strip()
