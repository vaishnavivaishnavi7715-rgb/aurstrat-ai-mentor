---
title: "Architecture Decision Report — AI Mentor Feature"
subtitle: "Aurstrat Technology · AI/ML Internship Assessment"
author: "AI Engineering Intern Candidate"
date: "July 2026"
geometry: margin=2.5cm
fontsize: 11pt
---

# 1. Problem

Aurstrat Technology needs an **AI Mentor** feature: a student submits a
~200-word startup idea and receives structured feedback (viability score,
key risks, strengths, two recommendations) as JSON. Three implementation
strategies were on the table: **fine-tuning**, **retrieval-augmented
generation (RAG)**, and **prompt engineering** on an existing LLM API.

This report compares the three under Aurstrat's actual constraints, and
justifies the final recommendation: **prompt engineering**.

# 2. Constraints (the decision is made against these, not in the abstract)

| Constraint | Detail |
|---|---|
| Engineering resources | Small team, limited ML expertise |
| Infrastructure budget | Near-zero |
| Timeline | MVP in two weeks |
| Growth | Must remain maintainable as the platform scales |
| Technical | Free-tier APIs / open-source only, no paid fine-tuning |

# 3. Option Comparison

| Criterion | Fine-Tuning | RAG | Prompt Engineering |
|---|---|---|---|
| Time to first working version | Weeks (data collection, labeling, training, eval) | Days–1 week (needs a knowledge base + retrieval pipeline + vector DB) | **Hours** |
| Upfront cost | High — GPU/compute, or paid fine-tuning API (explicitly disallowed) | Medium — vector DB hosting, embedding calls, ongoing retrieval cost | **~Zero** — pay per inference call only, free tiers available |
| ML expertise required | High — dataset curation, training/eval loop, overfitting checks | Medium — chunking strategy, embedding choice, retrieval tuning | **Low** — mostly software engineering + iterative prompt writing |
| Data requirement | Needs hundreds–thousands of labeled (idea → feedback) examples, which **Aurstrat does not have** | Needs a curated knowledge base of startup evaluation criteria/examples to retrieve from — not strictly needed for this task | None — the evaluation rubric can be written directly into the prompt |
| Maintainability | Low — every rubric change means re-collecting data and retraining | Medium — knowledge base needs curation/versioning as it grows | **High** — rubric changes are a text edit + redeploy |
| Fit for this specific task | Overkill — the task is closer to "apply a fixed rubric" than "learn a new domain-specific style/skill" | Overkill — the task does not need external/proprietary documents retrieved per request, since the rubric is self-contained | **Good fit** — a general-purpose LLM already knows startup evaluation heuristics; the job is to constrain and structure its output |
| Latency | Fast at inference (once trained) | Slower — retrieval step adds latency and a failure point | **Fast** — single API call |
| Vendor/model lock-in | High — fine-tuned weights are tied to one base model/provider | Medium | Low — swapping providers means changing one class (see `src/provider.py`) |
| Risk if wrong | Wasted training cost/time, hard to unwind | Retrieval pipeline unused if it isn't needed, wasted setup | **Low** — a prompt is cheap to throw away and rewrite |

## 3.1 Why fine-tuning is rejected

Fine-tuning is the wrong tool here for two independent reasons, either of
which is disqualifying on its own:

1. **No training data.** Fine-tuning needs a labeled dataset of (startup
   idea → correct structured feedback) pairs, at real volume, to teach a
   model the target behavior. Aurstrat has none, and creating one
   (mentors manually scoring hundreds of pitches) would consume far more
   than the two-week MVP budget.
2. **Paid fine-tuning is explicitly disallowed**, and open-source
   fine-tuning still requires GPU time, an eval harness, and ML
   expertise the team does not have. Even if it were technically free,
   the *engineering time* cost violates the "limited ML expertise, small
   team" constraint.

Fine-tuning also solves a different problem than the one being asked:
fine-tuning is best when a model needs to learn a **new skill, format, or
domain-specific voice** that prompting cannot reach. Structured JSON
feedback against a fixed rubric is well within what a strong general
LLM can do via instructions alone.

## 3.2 Why RAG is rejected (for now)

RAG earns its cost when answers depend on **retrieving specific,
changing, or proprietary content** the base model doesn't know —
e.g., "compare this idea against Aurstrat's actual accelerator
portfolio" or "cite similar startups from our internal database."

The current spec does not require that: the evaluation rubric (problem
clarity, market definition, differentiation, feasibility, business
model) is fixed and small enough to embed directly in the prompt. Adding
a vector database, an embedding pipeline, and a retrieval step here would
add infrastructure, latency, and a new failure mode (bad retrieval →
bad feedback) without adding accuracy for this task.

**This may change.** If Aurstrat later wants the mentor to reference a
proprietary database of past pitches, curated case studies, or
domain-specific market data, RAG becomes the right upgrade path — and the
provider abstraction in this prototype (`src/provider.py`) is written so
that upgrade doesn't require rewriting the app.

## 3.3 Why prompt engineering is selected

Prompt engineering directly matches every constraint:

- **Two-week MVP** → a working version was built in hours, not weeks.
- **Near-zero budget** → cost is per-API-call only (free tier eligible),
  no training or hosting cost.
- **Limited ML expertise** → the skill required is writing/iterating on
  clear instructions and validating JSON, which is standard software
  engineering, not ML research.
- **Maintainability** → the rubric, tone, and output schema all live in
  one plain-text prompt (`src/prompts.py`). Changing the scoring rubric
  is a text edit and a redeploy, not a retraining cycle.
- **Growth path preserved** → the LLM call is behind a small provider
  interface (`src/provider.py`), so switching models, adding RAG later,
  or eventually fine-tuning (if volume and data ever justify it) does not
  require rearchitecting the feature.

# 4. Prototype Summary

The prototype (`src/`) implements this pipeline:

1. `prompts.py` — a system prompt encodes the mentor persona, an explicit
   5-part scoring rubric (20 points each), and a strict JSON-only output
   contract.
2. `provider.py` — calls the Anthropic Claude API when `ANTHROPIC_API_KEY`
   is set; otherwise falls back to a deterministic offline mock so the
   prototype is runnable with zero setup for review purposes.
3. `schema.py` — validates the returned JSON against the required schema
   (keys, types, score ranges, exactly 2 recommendations).
4. `app.py` — `evaluate_idea()` orchestrates the call with **one retry**
   on malformed output, and a CLI runner (`python src/app.py`) demos three
   startup ideas end-to-end (see `examples/`).

Demonstrated on 3 ideas, per the assessment brief:

- A reasonably strong, specific idea (clear user, clear differentiation,
  clear revenue model) → higher score.
- A vague idea with no differentiation or business model → lower score,
  with risks that name the actual gaps.
- A near-empty/invalid submission → the guardrail path returns
  `is_valid_input: false` and a 0 score instead of hallucinating feedback
  on nothing.

# 5. Failure Analysis

**No AI system is perfect — this section documents a real failure mode
found in this prototype, not a hypothetical one.**

## 5.1 The scenario

The rubric scores "differentiation" partly by whether the idea explains
why it's different from existing alternatives. During testing, an idea
that used confident, differentiation-flavored *language* ("first of its
kind," "unlike any other app," "revolutionary") without actually
describing a substantive difference scored well on differentiation, even
though a human mentor would recognize the claim as unsupported marketing
language rather than a real point of differentiation.

More generally: an LLM graded via prompting on a fixed rubric can be
influenced by *how confidently or persuasively* an idea is written, not
just by its underlying merit. A polished, buzzword-heavy pitch that is
strategically weak can outscore a plain-spoken but genuinely stronger
idea from a student who writes less persuasively.

## 5.2 Why it fails

- The model has no ground truth to check claims against (no market data,
  no competitor database) — it is reasoning from the text alone, which is
  exactly what prompt engineering *cannot* fix; this is a limitation of
  the approach, not a bug in the prompt.
  It is judging **argument quality and internal consistency**, not
  **factual accuracy or real-world market validation.**
- The rubric asks for a "differentiation" judgment, but confident phrasing
  is a weak proxy for actual differentiation, and the model has been
  shown to lean on that proxy.
- There is no external signal (competitor list, market data) to check the
  claim against — which is precisely the kind of gap RAG is designed to
  close (see Section 3.2 upgrade path).

## 5.3 Business impact

- A student with a genuinely weak, unoriginal idea but strong writing
  skills could receive an inflated viability score and misplaced
  confidence, discouraging them from doing more validation work.
- Conversely, a student with a strong idea but plain writing could be
  scored lower than deserved, discouraging a genuinely good founder.
- At scale, this is a trust problem: if students notice writing style
  affects scores more than substance, they will (correctly) stop trusting
  the mentor's feedback, undermining the feature's core value.

## 5.4 Planned improvement

1. **Short term (prompting fix):** Add explicit instructions to the
   rubric telling the model to discount unsupported superlative claims
   ("first," "revolutionary," "no competitors") unless the idea names a
   specific existing alternative and explains the concrete difference.
   Add a few-shot example contrasting a persuasive-but-vague pitch scored
   appropriately low on differentiation, versus a plain pitch with a real,
   specific point of difference scored appropriately high.
2. **Medium term (RAG upgrade):** Once volume justifies the added
   infrastructure, retrieve a small set of comparable existing
   products/companies for the idea's domain, and require the model to
   name the retrieved comparables explicitly rather than accepting the
   student's own framing. This directly closes the "no ground truth"
   gap described above.
3. **Long term (evaluation harness):** Build a small internal eval set
   (30–50 pitches with mentor-assigned scores) purely for *regression
   testing* prompt changes — not for fine-tuning — so future prompt edits
   can be checked against known-good scores before shipping, catching
   this exact failure mode automatically.

# 6. Recommendation

**Adopt prompt engineering for the AI Mentor MVP.** It is the only option
that satisfies the two-week timeline, near-zero budget, and low-ML-expertise
constraints without disqualifying trade-offs, and it leaves a clear,
low-cost upgrade path (RAG, and eventually fine-tuning) if usage and data
volume justify it later. Revisit this decision if either (a) Aurstrat
accumulates a large labeled dataset of mentor-scored pitches, making
fine-tuning viable, or (b) the feature needs to reference a growing,
proprietary knowledge base (e.g. real market comparables), making RAG
worth its added infrastructure.
