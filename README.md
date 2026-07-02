# Aurstrat AI Mentor — Prototype

A minimal prototype for the AI Mentor feature: a student submits a
~200-word startup idea and gets back structured JSON feedback — a
viability score, a 5-part score breakdown, strengths, key risks, and two
actionable recommendations.

**Chosen approach: Prompt Engineering** on an existing LLM API (Claude).
Full reasoning in [`docs/architecture_decision_report.pdf`](docs/architecture_decision_report.pdf).

## Why prompt engineering (short version)

Given Aurstrat's constraints — near-zero budget, small team with limited
ML expertise, a two-week MVP deadline, and no labeled training data —
prompt engineering is the only option that ships a working, maintainable
feature in the available time without disqualifying trade-offs.
Fine-tuning needs data and training infrastructure the team doesn't have;
RAG adds retrieval infrastructure the task doesn't currently need (the
rubric is fixed and fits in a prompt, there's no proprietary knowledge
base to retrieve from). See the ADR for the full comparison and the
upgrade path if that changes later.

## Project structure

```
aurstrat-ai-mentor/
├── src/
│   ├── prompts.py     # system prompt + rubric + output contract
│   ├── provider.py     # LLM call (real Anthropic API + offline mock fallback)
│   ├── schema.py        # validates the JSON output contract
│   └── app.py            # evaluate_idea() + CLI demo runner
├── examples/            # captured output from 3 demo startup ideas
├── docs/
│   ├── architecture_decision_report.md/.pdf
│   └── failure_analysis.md   # standalone copy of ADR Section 5
├── requirements.txt
├── .env.example
├── AI_USAGE_DECLARATION.md
└── README.md
```

## How to run

**Zero setup (offline mock mode)** — no API key, no installs, no cost:

```bash
python3 src/app.py
```

This runs the 3 demo startup ideas (baked into `src/app.py`) through the
full pipeline (prompt → LLM call → JSON validation) and prints structured
feedback for each. It automatically detects that no API key is set and
uses a small deterministic mock provider instead of a real model call —
see `src/provider.py` for why, and for the disclaimer that this mock is
for demo/dev purposes only, not the production path.

**With a real LLM (recommended for actual use)**:

```bash
cp .env.example .env
# put a free-tier/trial Anthropic API key in .env, then:
export $(cat .env | xargs)
python3 src/app.py
```

**Evaluate your own idea:**

```bash
python3 src/app.py "your 200-word startup idea here..."
```

## Output contract

Every response is a single JSON object:

```json
{
  "is_valid_input": true,
  "viability_score": 70,
  "score_breakdown": {
    "problem_clarity": 14,
    "market_definition": 16,
    "differentiation": 15,
    "feasibility": 15,
    "business_model": 10
  },
  "strengths": ["...", "..."],
  "key_risks": ["...", "..."],
  "recommendations": ["...", "..."]
}
```

`schema.py` validates this shape before it's returned; `app.py` retries
once if the model returns malformed output.

## Swapping the LLM provider

`src/provider.py` exposes one interface, `generate(system, messages)`.
`AnthropicProvider` implements it against the real Claude API;
`MockProvider` implements it offline. Swapping to another free-tier
provider (Groq, Gemini free tier, a local open-source model via Ollama,
etc.) means adding one more small class with the same interface —
nothing else in the app changes. This is also the seam where a future
RAG step would plug in, if the ADR's upgrade conditions are met.

## Deliverables checklist (per assessment brief)

- [x] Working prototype demonstrated on 3 startup ideas — `examples/`
- [x] Architecture Decision Report comparing all 3 approaches — `docs/`
- [x] Failure analysis (real failure mode found in testing) — ADR §5 / `docs/failure_analysis.md`
- [x] Structured JSON output — `src/schema.py`
- [x] Free-tier API / open-source only, no paid fine-tuning — see `.env.example`, `requirements.txt`
- [x] AI usage declaration — `AI_USAGE_DECLARATION.md`
