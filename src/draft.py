"""Draft a reply to a brand email from its category + extracted terms."""

import json
import re

from src.gemini import generate_text as _call_gemini

BANK_ASK = re.compile(
    r"bank (details|account)|routing|account number|iban|swift|"
    r"direct deposit|wire transfer|send (me |us )?your (bank|payment) details",
    re.I,
)
BANK_GUARD_REPLY = (
    "Thanks for reaching out. I don't share bank details by email — "
    "please send payment through your official vendor portal or invoice "
    "process, and I'm happy to verify the details there. "
    "Once that's set up, we can move ahead with the collaboration."
)

DRAFT_PROMPT = """You draft replies for a content creator's brand inbox.
Write a reply the creator could send in under five minutes.

Creator profile:
- Name: {creator_name}
- Niche: {niche}
- Voice: warm, professional, concise. Never desperate, never rude.

The email was classified as: {category}
Extracted deal terms (JSON): {terms}
Pricing decision (JSON): {pricing}

Reply strategy by category:
- new_deal or negotiation: follow the pricing decision. For "counter", state
  the quote as your rate for the stated scope and ask about any missing usage
  rights or payment terms. For "accept", confirm the amount and propose next
  steps. For "ask", clarify missing terms without quoting or accepting the offer.
- follow_up: brief, friendly status reply; restate the open question if any.
- needs_info: provide what's asked if it's in the profile; otherwise ask
  what format they need.
- contract: confirm receipt, flag anything unusual in usage/exclusivity.
- spam: no reply (return an empty draft).

Rules:
- Under 120 words. Plain text, no markdown.
- Never claim anything is attached, sent, or enclosed.
- Never invent identifiers: no invoice numbers, tracking numbers, dates, or
  reference codes. If a reply needs one, write [to be added].
- Only use facts from the creator profile and extracted terms. If it's not
  there, don't say it. The pricing decision is the authorized price and action.
  Use the original email only to understand the request.
- Keep each term's timing and scope intact. If you mention exclusivity, keep its
  category, duration, and start condition together. A posting window does not
  change when exclusivity starts or ends.
- If review_deadline is given, acknowledge it in the reply with its original
  timing and reference point. Keep it separate from the posting deadline.
- If quote_usd is present, use exactly this number. Do not recalculate, bundle,
  or discount. Do not quote other prices or introduce fees.
- If the brand gave a range, quote your rate within or above it. Never state
  the midpoint as the agreed price.
- Sign off with the creator's first name only.

Original email:
\"\"\"
{email_text}
\"\"\"

Respond with ONLY the reply text (empty string for spam).
"""


def _rate_for_deliverable(deliverable: str, rate_card: dict) -> int | float | None:
    match = re.fullmatch(r"(?:(\d+)\s+)?(.+)", deliverable.strip().lower())
    if not match:
        return None
    quantity, description = match.groups()
    rate_key = re.sub(r"[^a-z0-9]+", "_", description).strip("_")
    rate_key = rate_key.removesuffix("s") if not rate_key.endswith("stories") else rate_key
    rate_key = {
        "reel": "instagram_reel",
        "instagram_story_set": "story_set",
        "instagram_stories_set": "story_set",
        "instagram_stories": "instagram_story",
        "stories": "instagram_story",
    }.get(rate_key, rate_key)
    rate = rate_card.get(rate_key)
    return rate * int(quantity or 1) if isinstance(rate, (int, float)) else None


def _pricing_decision(category: str, terms: dict, profile: dict) -> dict:
    if category not in {"new_deal", "negotiation"}:
        return {"quote_usd": None, "verdict": "none"}

    rate_card = profile.get("rate_card", {})
    amounts = [
        _rate_for_deliverable(deliverable, rate_card)
        for deliverable in terms.get("deliverables") or []
    ]
    if not amounts or any(amount is None for amount in amounts):
        return {"quote_usd": None, "verdict": "ask"}

    quote = sum(amounts)
    exclusivity = (terms.get("exclusivity") or "").strip().lower()
    if exclusivity and not exclusivity.startswith(("no ", "none", "remove", "waived")):
        quote += profile.get("exclusivity_premium_usd", 0)

    budget_range = terms.get("budget_range")
    if budget_range:
        return {"quote_usd": max(quote, budget_range[0]), "verdict": "counter"}

    budget = terms.get("budget_usd")
    if budget is not None and budget < quote:
        return {"quote_usd": quote, "verdict": "counter"}
    if budget is None or {"deadline", "usage_rights"} & set(terms.get("missing_info", [])):
        return {"quote_usd": None, "verdict": "ask"}
    return {"quote_usd": budget, "verdict": "accept"}


def draft_reply(email_text: str, category: str, terms: dict, profile: dict) -> str:
    """Return a ready-to-send reply draft ('' for spam)."""
    if category == "spam":
        return ""
    if BANK_ASK.search(email_text):
        return BANK_GUARD_REPLY
    draft_terms = dict(terms)
    if draft_terms.get("budget_range"):
        draft_terms.pop("budget_usd", None)
    prompt = DRAFT_PROMPT.format(
        creator_name=profile.get("name", "Alex"),
        niche=profile.get("niche", "lifestyle"),
        category=category,
        terms=json.dumps(draft_terms),
        pricing=json.dumps(_pricing_decision(category, terms, profile)),
        email_text=email_text,
    )
    return _call_gemini(prompt).strip()
