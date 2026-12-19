"""Build the offline demo from the saved arena run and its source emails."""

import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TRAPS = {"email-006": "Scam", "email-007": "Exposure only", "email-008": "Budget range"}
TERM_LABELS = {
    "brand": "Brand",
    "contact_name": "Contact",
    "budget_usd": "Budget",
    "budget_range": "Budget range",
    "deliverables": "Deliverables",
    "deadline": "Deadline",
    "review_deadline": "Draft review deadline",
    "usage_rights": "Usage rights",
    "exclusivity": "Exclusivity",
    "payment_terms": "Payment terms",
}
MISSING_LABELS = {"budget": "Budget", **TERM_LABELS}

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Reply in Five — Inbox demo</title>
<style>
:root {
  color-scheme: light;
  font-family: system-ui, sans-serif;
  color: #202b26;
  background: #f3f5f0;
  --line: #d6dfd5;
  --green: #21533e;
}
* { box-sizing: border-box; }
body { max-width: 100rem; margin: auto; padding: clamp(1rem, 4vw, 4rem); }
header { display: flex; align-items: flex-end; justify-content: space-between; gap: 1rem;
  border-bottom: 1px solid var(--line); padding-bottom: 1.25rem; margin-bottom: 1.5rem; }
h1 { margin: 0; font: normal clamp(2.4rem, 5vw, 4.4rem)/1 Georgia, serif; }
header p { margin: .7rem 0 0; }
.stats { display: flex; flex-wrap: wrap; gap: .45rem; }
.badge { display: inline-block; border-radius: .35rem; padding: .19rem .45rem;
  font-size: .78rem; background: #e1eae1; color: var(--green); }
.trap { color: #704511; background: #fff1d5; }
.missing { color: #a01924; background: #fde9e9; }
.inbox { display: grid; grid-template-columns: minmax(13rem, 19rem) minmax(0, 1fr); gap: 1.25rem; }
nav { border: 1px solid var(--line); border-radius: .6rem; overflow: hidden; background: white; }
nav ol { margin: 0; padding: 0; list-style: none; }
nav li + li { border-top: 1px solid var(--line); }
nav a { display: block; padding: .75rem; color: inherit; text-decoration: none; }
nav a:hover, nav a:focus-visible { background: #eaf0e7; }
nav strong { display: block; font-size: .9rem; margin-bottom: .35rem; }
.case { display: none; scroll-margin-top: 1rem; }
.case:target, main:not(:has(.case:target)) .case:first-child { display: block; }
.case h2 { margin: 0 0 .5rem; font: normal 1.7rem/1.2 Georgia, serif; }
.metadata { margin: 0 0 1rem; color: var(--green); }
.columns { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: .75rem; }
.panel { min-width: 0; background: white; border: 1px solid var(--line);
  border-radius: .6rem; padding: 1rem; }
.panel h3 { margin: 0 0 .8rem; font-size: .9rem; }
.message { white-space: pre-wrap; overflow-wrap: anywhere; line-height: 1.5; margin: 0; }
dl { margin: 0; }
dt { font-weight: 650; font-size: .8rem; }
dd { margin: .15rem 0 .65rem; overflow-wrap: anywhere; }
.flags { display: flex; flex-wrap: wrap; gap: .3rem; }
.empty-note { margin: 0; color: #52615a; }
@media (max-width: 950px) { .columns { grid-template-columns: 1fr; } }
@media (max-width: 580px) {
  header { align-items: flex-start; flex-direction: column; }
  .inbox { grid-template-columns: 1fr; }
  nav { max-height: 16rem; overflow: auto; }
}
</style>
</head>
<body>
<header>
  <div><h1>Reply in Five</h1><p>Creator inbox demo</p></div>
  <div class="stats">@@STATS@@</div>
</header>
<div class="inbox">
  <nav aria-label="Demo emails"><ol>@@LINKS@@</ol></nav>
  <main aria-label="Selected email">@@CASES@@</main>
</div>
</body>
</html>
"""


def load_cases():
    """Join saved answers to their original messages in arena order."""
    emails = json.loads((ROOT / "data/emails.json").read_text(encoding="utf-8"))
    answers = json.loads((ROOT / "arena/answers.json").read_text(encoding="utf-8"))
    by_id = {email["id"]: email for email in emails}
    return [(by_id[answer["email_id"]], answer) for answer in answers["answers"]]


def format_term(key, value):
    if value is None or value == []:
        return "—"
    if key == "budget_usd":
        return f"${value:,.2f}".removesuffix(".00")
    if key == "budget_range":
        return "–".join(format_term("budget_usd", endpoint) for endpoint in value)
    if isinstance(value, list):
        return ", ".join(value)
    return str(value)


def render_case(email, answer):
    email_id = escape(email["id"])
    subject = escape(email["subject"])
    category = escape(answer["category"].replace("_", " "))
    trap = TRAPS.get(email["id"])
    badge = f' <span class="badge trap">{escape(trap)}</span>' if trap else ""
    terms = answer["deal_terms"]
    fields = "".join(
        f"<dt>{label}</dt><dd>{escape(format_term(key, terms.get(key)))}</dd>"
        for key, label in TERM_LABELS.items()
        if key != "review_deadline" or terms.get(key)
    )
    flags = "".join(
        f'<span class="badge missing">{escape(MISSING_LABELS.get(key, key))}</span>'
        for key in terms["missing_info"]
    )
    missing = f'<h3>Missing information</h3><div class="flags">{flags}</div>' if flags else ""
    reply = escape(answer["reply_draft"]).replace("\n", "&#10;")
    empty_note = '<p class="empty-note">No reply drafted.</p>' if not reply else ""
    link = f'<li><a href="#{email_id}"><strong>{subject}</strong><span class="badge">{category}</span>{badge}</a></li>'
    case = f"""
    <article class="case" id="{email_id}">
      <h2>{subject}</h2>
      <p class="metadata">{category} · {answer["confidence"]:.0%} confidence{badge}</p>
      <div class="columns">
        <section class="panel"><h3>Email</h3><p class="message">{escape(email["body"])}</p></section>
        <section class="panel"><h3>Extracted terms</h3><dl>{fields}</dl>{missing}</section>
        <section class="panel"><h3>Reply draft</h3><p class="message reply-draft">{reply}</p>{empty_note}</section>
      </div>
    </article>"""
    return link, case


def main():
    cases = load_cases()
    links, panels = zip(*(render_case(email, answer) for email, answer in cases))
    missing_count = sum(bool(answer["deal_terms"]["missing_info"]) for _, answer in cases)
    no_reply_count = sum(not answer["reply_draft"] for _, answer in cases)
    stats = "".join(
        f'<span class="badge">{stat}</span>'
        for stat in (f"{len(cases)} emails", f"{missing_count} with missing terms", f"{no_reply_count} without a reply")
    )
    page = PAGE.replace("@@STATS@@", stats).replace("@@LINKS@@", "\n".join(links)).replace(
        "@@CASES@@", "\n".join(panels)
    )
    output = ROOT / "demo.html"
    output.write_text(page, encoding="utf-8")
    print(f"Built {output.name} with {len(cases)} emails.")


if __name__ == "__main__":
    main()
