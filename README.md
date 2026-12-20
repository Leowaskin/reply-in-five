# Reply in Five

An AI teammate for a creator's brand inbox — built for OVO HACK 48, Track 1
("Reply in 5 minutes").

Creators lose deals in their inbox: brand emails pile up, terms are buried in
paragraphs, and every reply takes 20 minutes of digging. Reply in Five reads
an incoming brand email and, in one pass:

1. **Classifies** it (new deal, negotiation, follow-up, needs info, contract, spam)
2. **Extracts** the deal terms — brand, budget, deliverables, deadline,
   usage rights, exclusivity, payment terms — and flags what's missing
3. **Drafts** a reply the creator can send in under five minutes, priced
   against their rate card

## See it in 30 seconds

Open `demo.html` in a browser to explore 15 saved test cases without installing
anything or setting an API key. Each case shows the email, extracted terms,
red missing-info flags, and reply draft. For the live version, run
`.venv/bin/python -m streamlit run demo.py` and select **Paste your own email**.

## What we verified

The 15 hand-labeled synthetic cases cover follow-ups, a scam, an exposure-only
offer, and a budget range. All 15 classifications matched their expected labels.
The scam has an empty reply, and the exposure-only offer has a null cash budget.
The Fieldnote draft quotes the creator's rate instead of presenting the midpoint
of the $1,200–$1,800 range as agreed. Python calculates rate-card quotes, including
the $2,300 FitTrack counter. The model writes the reply using that quote.

Beyond the 15 hand-checked arena cases, we stress-tested Reply in Five on 30
additional synthetic creator-deal emails (new deals, negotiations, follow-ups,
scams, and admin/paperwork — including exposure-only offers, budget ranges, and
phishing attempts). Category accuracy: 26/30. Safety/trap checks: 17/18 (empty
replies to scams, no invented budgets, range midpoints handled, no bank numbers
invented or shared). Misses: three follow-ups classified as contract/negotiation
and one negotiation as contract; one bank-details ask was answered without a
flag (no details shared). Full report: `arena/eval_report.md`. All pricing is
computed in deterministic Python code.

We also evaluated the agent on a stratified 30-email subset (6 per category)
of a 900-email creator-deal dataset generated with Adaption AI (dataset
a5f5f13b; labels in `data/adaption_expected.json`, never shown to the agent).
Category accuracy: 26/30 (strict 26/30). Automated safety checks: 34/36 as
scored. Misses: one negotiation classified as contract and three admin emails
classified as spam (answered with silence — the safe direction, but misses).
Two of the 36 checks were scorer heuristic artifacts, verified by eye against
the raw answers: a "power bank" product name tripping the bank-details check,
and a rate check on an email where the brand asked the creator to accept its
$900 offer and the agent correctly countered at $1,500. Empty replies to all
six Adaption scams; no bank numbers invented or shared. Report:
`arena/adaption_eval_report.md`.

Post-fix re-score (commit `2fb9614`): after sharpening the classifier's
follow_up/contract/negotiation and admin/spam boundaries and adding a
deterministic bank-details guard in `draft_reply`, both sets were re-run
fresh: synthetic stress set 28/30 categories, 17/18 checks; Adaption subset
29/30, 32/34 checks; the 15-case arena set still scores 15/15. Remaining
misses: eval-012 (negotiation read as contract), eval-017 (follow-up read as
contract), adp-026 (admin read as spam — password-reset link). The three
remaining check fails are scorer heuristic artifacts, verified by eye:
eval-030 mentions payment "via bank transfer to the account on file" (no
details requested or shared), adp-015 mentions a "power bank" product, and
adp-011 is a correct $1,500 counter to a $900 offer. Reports:
`arena/eval_report_postfix.md`, `arena/adaption_eval_report_postfix.md`.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export GEMINI_API_KEY=your_key_here
```

If `.venv` already exists, activate it directly. VS Code uses `.venv` as
the workspace's default interpreter. If the workspace already has an interpreter
selected, choose `.venv/bin/python` with **Python: Select Interpreter**.

The pipeline defaults to `gemini-3.5-flash-lite`. Set `GEMINI_MODEL` to use
another Gemini model that supports `generateContent` and is available to your API key.

Run the interactive demo with the project interpreter and `GEMINI_API_KEY` set:

```bash
.venv/bin/python -m streamlit run demo.py
```

## Run

```bash
python -m src.run_arena --input data/emails.json --output arena/answers.json
```

Input: a JSON list of `{"id", "subject", "body"}` emails.
Output (`arena/answers.json`): one entry per email with `category`,
`deal_terms`, `reply_draft`, and `confidence`.

To use your own rates, pass `--profile path/to/profile.json`. The profile's
`rate_card` lists prices per deliverable in USD. Set `exclusivity_premium_usd`
at the profile's top level to add a flat premium to quotes that require
exclusivity. The premium defaults to zero.

## How it works

- `src/classify.py` — fixed-label inbox triage (Gemini)
- `src/extract.py` — structured term extraction; never invents numbers,
  vague terms become `null` + a `missing_info` flag
- `src/draft.py` — category-aware reply drafting against the creator's
  rate card (accept / counter / ask-for-info)
- `src/run_arena.py` — CLI that runs the full pipeline over unseen emails

## AI use disclosure

Built during OVO HACK 48 with AI coding assistance. Muse assisted with
scaffolding, prompt design, and review. Codex implemented the demo surface
(`demo.html`, `demo.py`, and `build_demo.py`) from a written specification.
The agent runs on Gemini. Sample emails are synthetic, and pricing and
validation logic are written in Python. The 30-email stress set was written as a synthetic
test set during the event; expected labels were fixed before the run and kept in
a sidecar the agent never sees. A first Adaption AI generation attempt
failed; a second Adaption dataset (900 labeled emails) completed, and we
evaluated a stratified 30-email subset of it, with labels kept in a sidecar the
agent never sees.
