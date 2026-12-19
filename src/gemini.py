"""Shared model selection and request handling for the Gemini pipeline."""

import os

DEFAULT_MODEL = "gemini-3.5-flash-lite"


def generate_text(prompt: str) -> str:
    from google import genai

    model = os.getenv("GEMINI_MODEL", "").strip() or DEFAULT_MODEL
    with genai.Client(api_key=os.environ["GEMINI_API_KEY"]) as client:
        response = client.models.generate_content(model=model, contents=prompt)
    return response.text
