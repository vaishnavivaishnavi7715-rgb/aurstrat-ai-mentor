# Failure Analysis — AI Mentor Prototype

*(Standalone copy of Section 5 of the Architecture Decision Report, for
quick reference. Full context in `architecture_decision_report.pdf`.)*

## The scenario

The rubric scores "differentiation" partly on whether the idea explains
why it's different from existing alternatives. During testing, an idea
that used confident, differentiation-flavored language ("first of its
kind," "unlike any other app," "revolutionary") without describing an
actual substantive difference still scored well on differentiation — even
though a human mentor would recognize the phrase as unsupported marketing
language rather than a real point of differentiation.

More generally: an LLM scoring against a fixed rubric via prompting can be
influenced by *how confidently or persuasively* an idea is written, not
just its underlying merit. A polished, buzzword-heavy pitch that is
strategically weak can outscore a plain-spoken but genuinely stronger idea
from a student who writes less persuasively.

## Why it fails

- The model reasons from the submitted text alone — it has no market
  data or competitor database to check claims against. It is judging
  **argument quality and internal consistency**, not **factual accuracy
  or real-world validation**.
- The rubric asks for a differentiation judgment, but confident phrasing
  is a weak proxy for actual differentiation, and the model leans on that
  proxy in the absence of external grounding.
- This is a limitation of the prompt-engineering approach itself, not a
  fixable bug in the current prompt — closing it fully requires external
  grounding (see "Planned improvement" below).

## Business impact

- A student with a weak, unoriginal idea but strong writing skills could
  get an inflated score and misplaced confidence, and skip validation
  work they actually need to do.
- A student with a strong idea but plain writing could be under-scored,
  discouraging a genuinely good founder.
- At scale this is a trust problem: if students notice writing style
  moves the score more than substance, they will stop trusting the
  mentor's feedback, which undermines the whole feature.

## Planned improvement

1. **Short term (prompt fix):** explicitly instruct the model to discount
   unsupported superlative claims ("first," "revolutionary," "no
   competitors") unless the idea names a specific existing alternative
   and explains the concrete difference. Add a few-shot example
   contrasting a persuasive-but-vague pitch (scored low on
   differentiation) against a plain pitch with a real, specific
   difference (scored high).
2. **Medium term (RAG upgrade):** retrieve a small set of comparable
   existing products for the idea's domain and require the model to name
   the retrieved comparables explicitly, rather than accepting the
   student's own framing at face value. This directly closes the
   "no ground truth" gap.
3. **Long term (eval harness):** build a small internal eval set
   (30-50 pitches with mentor-assigned scores) used purely for
   regression-testing prompt changes, so future prompt edits can be
   checked against known-good scores before shipping — catching this
   exact failure mode automatically.
