"""Classify an incoming brand email into one inbox category."""

import json

from src.gemini import generate_text as _call_gemini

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
- negotiation: back-and-forth on price, rates, or deal terms, including a brand
  accepting or rejecting a number. Active price talk beats paperwork mentions.
  Restating an agreed fee in a status update is not active price talk.
- follow_up: references an earlier thread and chases a reply or status, or nudges
  on something already discussed, even if it mentions paperwork. A scheduling
  update on the same deal with the same fee and scope can be a follow-up.
- needs_info: asks the creator for information (media kit, rates, stats)
- contract: new paperwork or logistics, such as sending an agreement, tax forms,
  signatures, or onboarding documents, with no prior-thread chase or active
  price talk. This also covers routine admin updates on invoices and logistics.
- spam: a scam, with signals such as an implausible payout, an unsolicited
  credential or bank-details request, impersonation, or pressure tactics.

If the email mainly chases a previous conversation, it is follow_up; if it mainly
moves price, it is negotiation; contract is only for new paperwork with neither.
Admin means legitimate logistics from an identifiable brand or service, such as
scheduling, shipping, invoicing process, or asset delivery, with no payment lure,
urgency trick, or request for credentials or bank details. When an email is
plausibly legitimate logistics, prefer contract (or needs_info for a request
for ordinary creator information) over spam. A mass notice about routine
maintenance or a policy update is not a scam signal by itself.

Respond with ONLY a JSON object: {{"category": "<one category>", "confidence": <0.0-1.0>}}

Email:
\"\"\"
{email_text}
\"\"\"
"""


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
