"""Extract structured deal terms from a brand email.

Core of Reply in Five: given a raw brand email, pull out the terms a
creator (or their manager) needs to decide in five minutes.
"""

import json
import os

EXTRACTION_PROMPT = """You are an assistant for a content creator's brand inbox.
Read the brand email below and extract the deal terms as JSON with exactly
these fields:

- brand: the company/brand name (string, or null)
- contact_name: sender's name if given (string, or null)
- budget_usd: total budget in USD as a number (or null if not stated;
  if a range is given, use the midpoint)
- deliverables: list of strings, each one deliverable (e.g. "1 Instagram Reel")
- deadline: posting/delivery deadline as ISO date YYYY-MM-DD (or null)
- usage_rights: what usage/licensing the brand asks for (string, or null)
- exclusivity: any exclusivity requirement (string, or null)
- payment_terms: payment timing/terms if stated (string, or null)
- missing_info: list of important terms the email does NOT specify
  (choose from: budget, deliverables, deadline, usage_rights, payment_terms)

Rules:
- Only extract what the email actually states. Never invent numbers.
- If a term is vague ("competitive pay"), put null and list it in missing_info.
- Respond with ONLY the JSON object, no markdown fences.

Email:
\"\"\"
{email_text}
\"\"\"
"""


def _call_gemini(prompt: str) -> str:
    """Call Gemini via google-genai if available; raise otherwise."""
    from google import genai  # imported lazily so stubs work without the SDK

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    return response.text


def extract_terms(email_text: str) -> dict:
    """Return structured deal terms for one email."""
    raw = _call_gemini(EXTRACTION_PROMPT.format(email_text=email_text))
    terms = json.loads(raw.strip().strip("`").removeprefix("json").strip())
    # Normalize: guarantee every field exists so downstream code never KeyErrors.
    defaults = {
        "brand": None,
        "contact_name": None,
        "budget_usd": None,
        "deliverables": [],
        "deadline": None,
        "usage_rights": None,
        "exclusivity": None,
        "payment_terms": None,
        "missing_info": [],
    }
    defaults.update({k: v for k, v in terms.items() if k in defaults})
    return defaults
