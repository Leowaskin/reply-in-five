"""Shared model selection and request handling for the Gemini pipeline."""

import os
import time

DEFAULT_MODEL = "gemini-3.5-flash-lite"


def generate_text(prompt: str, _retries: int = 8) -> str:
    from google import genai

    model = os.getenv("GEMINI_MODEL", "").strip() or DEFAULT_MODEL
    delay = 20
    for attempt in range(_retries):
        try:
            with genai.Client(api_key=os.environ["GEMINI_API_KEY"]) as client:
                response = client.models.generate_content(model=model, contents=prompt)
            return response.text
        except Exception as exc:  # noqa: BLE001 - retry only rate limits
            msg = str(exc)
            if any(s in msg for s in ("429", "RESOURCE_EXHAUSTED", "503", "UNAVAILABLE", "500", "INTERNAL")):
                if attempt == _retries - 1:
                    raise
                print(f"  rate limited; waiting {delay}s (attempt {attempt + 1}/{_retries})...")
                time.sleep(delay)
                delay = min(delay * 1.6, 90)
                continue
            raise
