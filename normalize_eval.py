"""Normalize an Adaption dataset download into Reply in Five eval format.

Usage (in Leo's repo root):
    python normalize_eval.py <downloaded_file> [--out data/eval_emails.json] [--expected data/eval_expected.json]

Accepts: JSON array, JSON object with a list under a common key, JSONL, or CSV.
Adaption field names vary, so this maps common aliases:
  id: id / email_id / _id
  subject: subject / title / email_subject
  body: body / email_body / text / content / email / prompt / input
  expected_category: expected_category / category / label / expected / completion_category
If subject+body are combined in one text field, it splits on the first blank line
or a leading "Subject:" line when present.
Writes two files: the agent input (id/subject/body only) and a sidecar with
expected categories, so expected labels never leak into the agent run.
"""
import argparse, csv, json, sys
from pathlib import Path

ID_KEYS = ["id", "email_id", "_id", "uid"]
SUBJECT_KEYS = ["subject", "title", "email_subject"]
BODY_KEYS = ["body", "email_body", "text", "content", "email", "prompt", "input", "message"]
EXPECTED_KEYS = ["expected_category", "category", "label", "expected", "completion_category", "output_category"]
LIST_KEYS = ["data", "rows", "examples", "emails", "items", "results", "dataset"]

def pick(row, keys):
    for k in keys:
        if k in row and row[k] not in (None, ""):
            return row[k]
    return None

def split_subject_body(text):
    t = str(text).strip()
    if t.lower().startswith("subject:"):
        first, _, rest = t.partition("\n")
        return first.split(":", 1)[1].strip(), rest.strip()
    if "\n\n" in t:
        first, rest = t.split("\n\n", 1)
        if len(first) < 160 and "\n" not in first:
            return first.strip(), rest.strip()
    return "", t

def load_rows(path):
    p = Path(path)
    suffix = p.suffix.lower()
    if suffix == ".csv":
        with p.open(newline="", encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))
    text = p.read_text(encoding="utf-8-sig")
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        rows = []
        for line in text.splitlines():
            line = line.strip()
            if line:
                rows.append(json.loads(line))
        return rows
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k in LIST_KEYS:
            if isinstance(data.get(k), list):
                return data[k]
        return [data]
    raise ValueError("Unrecognized dataset format")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--out", default="data/eval_emails.json")
    ap.add_argument("--expected", default="data/eval_expected.json")
    args = ap.parse_args()
    rows = load_rows(args.input)
    emails, expected, skipped = [], {}, 0
    for i, row in enumerate(rows, 1):
        if isinstance(row, str):
            row = {"body": row}
        if not isinstance(row, dict):
            skipped += 1
            continue
        eid = str(pick(row, ID_KEYS) or f"eval-{i:03d}")
        subject = pick(row, SUBJECT_KEYS)
        body = pick(row, BODY_KEYS)
        if body is None:
            skipped += 1
            continue
        if subject is None:
            subject, body = split_subject_body(body)
        emails.append({"id": eid, "subject": str(subject), "body": str(body)})
        exp = pick(row, EXPECTED_KEYS)
        if exp is not None:
            expected[eid] = str(exp).strip()
    if not emails:
        print("No usable emails found. Check the download's columns.", file=sys.stderr)
        sys.exit(1)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(emails, indent=2))
    Path(args.expected).write_text(json.dumps(expected, indent=2))
    print(f"Wrote {len(emails)} emails -> {args.out}")
    print(f"Wrote {len(expected)} expected categories -> {args.expected}")
    if skipped:
        print(f"Skipped {skipped} unusable rows")
    if len(expected) < len(emails):
        print("WARNING: some emails have no expected_category; score_eval.py will list them as unscored.")

if __name__ == "__main__":
    main()
