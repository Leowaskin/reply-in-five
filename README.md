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

Built with AI assistance (Muse) for scaffolding and prompt design; the
agent itself runs on Gemini. All sample emails in `data/` are synthetic.
