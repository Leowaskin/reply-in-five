"""Extract structured deal terms from a brand email.

Core of Reply in Five: given a raw brand email, pull out the terms a
creator (or their manager) needs to decide in five minutes.
"""

import json

from src.gemini import generate_text as _call_gemini

EXTRACTION_PROMPT = """You are an assistant for a content creator's brand inbox.
Read the brand email below and extract the deal terms as JSON with exactly
these fields:

- brand: the company/brand name (string, or null)
- contact_name: sender's personal name if given (string, or null). An
  organization, department, or team signature is not a personal name.
- budget_usd: total budget in USD as a number (or null if not stated;
  if a range is given, use the midpoint). Count only monetary compensation
  for the collaboration. Ignore prize or payout claims in credential scams.
  Gifts, exposure, and vague pay offers do not establish a cash budget.
- budget_range: two numbers [minimum, maximum] for an explicit USD budget range,
  or null for a single amount or no range. Preserve both endpoints.
- deliverables: list of strings with a numeric quantity before each deliverable
  (e.g. "1 Instagram Reel", "2 Instagram Story sets"). Preserve the distinction
  between individual Stories and Story sets. Include explicitly identified
  campaign content even if already delivered. A draft or preview of the same
  content for review or approval is a milestone, not another deliverable.
- review_deadline: when a draft or preview is due for review, as stated (string
  or null). Keep relative timing and its reference point, such as
  "3 days before posting". Do not calculate a calendar date.
- deadline: posting or delivery date/window as a string (or null). Use ISO
  YYYY-MM-DD for a single date with a stated year. Preserve the wording of
  windows and dates without a stated year. Never infer a year. Exclude launch,
  signature, invoice, and payment dates unless explicitly also a posting or
  delivery deadline. A date when content already went live is not a deadline.
  Include separate dates for different deliverables if stated.
- usage_rights: what usage/licensing the brand asks for or explicitly waives
  (string, or null). For a waiver, quote the relevant source words verbatim.
  For example, "remove paid usage" must stay "remove paid usage". Reporting
  "none" or "all usage waived" in that case would change the scope.
- exclusivity: any exclusivity requirement (string, or null)
- payment_terms: payment timing/terms if stated (string, or null)
- missing_info: derive this list last from the fields you actually output.
  Include "budget" exactly when budget_usd is null, "deliverables" exactly when
  deliverables is empty, and "deadline", "usage_rights", and "payment_terms"
  exactly when their corresponding fields are null. No other labels are allowed.

Rules:
- Only extract what the email actually states. Never invent numbers.
- If a term is vague ("competitive pay"), put null and list it in missing_info.
- Respond with ONLY the JSON object, no markdown fences.

Email:
\"\"\"
{email_text}
\"\"\"
"""


def extract_terms(email_text: str) -> dict:
    """Return structured deal terms for one email."""
    raw = _call_gemini(EXTRACTION_PROMPT.format(email_text=email_text))
    terms = json.loads(raw.strip().strip("`").removeprefix("json").strip())
    # Normalize: guarantee every field exists so downstream code never KeyErrors.
    defaults = {
        "brand": None,
        "contact_name": None,
        "budget_usd": None,
        "budget_range": None,
        "deliverables": [],
        "deadline": None,
        "review_deadline": None,
        "usage_rights": None,
        "exclusivity": None,
        "payment_terms": None,
    }
    defaults.update({k: v for k, v in terms.items() if k in defaults})
    # The checklist must agree with the normalized fields, even if Gemini returns
    # extra labels or marks a populated field as missing.
    missing_info = [
        label
        for label, field in (
            ("budget", "budget_usd"),
            ("deliverables", "deliverables"),
            ("deadline", "deadline"),
            ("usage_rights", "usage_rights"),
            ("payment_terms", "payment_terms"),
        )
        if defaults[field] is None or (field == "deliverables" and not defaults[field])
    ]
    defaults["missing_info"] = missing_info
    return defaults
