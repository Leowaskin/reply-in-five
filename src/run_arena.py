"""Arena runner: process unseen brand emails -> arena/answers.json.

Usage:
    python -m src.run_arena --input data/emails.json --output arena/answers.json

Input format: a JSON list of {"id": str, "subject": str, "body": str}.
Output format (documented in README): {"answers": [ ... ]} with one entry
per email: category, extracted deal terms, reply draft, confidence.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.classify import classify_email
from src.draft import draft_reply
from src.extract import extract_terms

DEFAULT_PROFILE = {
    "name": "Alex",
    "niche": "lifestyle and tech reviews",
    "rate_card": {
        "instagram_reel": 1500,
        "instagram_post": 900,
        "tiktok_video": 1200,
        "youtube_integration": 3500,
        "story_set": 400,
    },
}


def process_email(email: dict, profile: dict) -> dict:
    text = f"Subject: {email.get('subject', '')}\n\n{email.get('body', '')}"
    classification = classify_email(text)
    terms = extract_terms(text)
    if classification["category"] == "spam":
        terms.update(budget_usd=None, budget_range=None)
        if "budget" not in terms["missing_info"]:
            terms["missing_info"].insert(0, "budget")
    reply = draft_reply(text, classification["category"], terms, profile)
    return {
        "email_id": email.get("id"),
        "category": classification["category"],
        "deal_terms": terms,
        "reply_draft": reply,
        "confidence": classification["confidence"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Reply in Five arena agent")
    parser.add_argument("--input", default="data/emails.json")
    parser.add_argument("--output", default="arena/answers.json")
    parser.add_argument("--profile", default=None, help="Optional creator profile JSON")
    args = parser.parse_args()

    emails = json.loads(Path(args.input).read_text())
    profile = DEFAULT_PROFILE
    if args.profile:
        profile = json.loads(Path(args.profile).read_text())

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    answers = []
    done = set()
    if output_path.exists():
        try:
            answers = json.loads(output_path.read_text()).get("answers", [])
            done = {a.get("email_id") for a in answers}
            if done:
                print(f"Resuming: {len(done)} answers already in {output_path}")
        except Exception:
            answers, done = [], set()
    for email in emails:
        if email.get("id") in done:
            print(f"Skipping {email.get('id')} (already done)")
            continue
        print(f"Processing {email.get('id')} ...")
        answers.append(process_email(email, profile))
        output_path.write_text(json.dumps({"answers": answers}, indent=2))

    print(f"Wrote {len(answers)} answers to {output_path}")


if __name__ == "__main__":
    main()
