# AI Usage Declaration

In the interest of transparency, this declares how AI assistance was used
in producing this submission.

## What AI assistance was used for

- Drafting and iterating on the system prompt / rubric wording in
  `src/prompts.py`.
- Drafting boilerplate Python (JSON parsing/repair, schema validation,
  CLI scaffolding) in `src/provider.py`, `src/schema.py`, `src/app.py`.
- Drafting and formatting the Architecture Decision Report and Failure
  Analysis documents.
- Generating the deterministic offline `MockProvider` heuristic used for
  zero-setup demo purposes.

## What was not delegated to AI

- The core decision (prompt engineering over fine-tuning/RAG) and its
  justification against Aurstrat's stated constraints.
- The specific failure mode described in the Failure Analysis — this was
  identified by actually running test inputs through the prototype and
  inspecting the outputs, not by asking an AI to imagine a plausible
  failure.
- Final review, editing, and verification that the code runs end-to-end
  (see `examples/` for captured real output from 3 runs).

## Why this matters for the assessment

The assessment brief asks us to demonstrate *how we think*, not just what
we produce. Using AI tools to accelerate implementation while keeping the
architectural reasoning, trade-off analysis, and failure investigation as
first-person work is itself consistent with the "engineering judgment
over technical complexity" spirit of the assessment — the same judgment
call a small startup team would make about where to spend AI-assisted
speed versus where to think carefully by hand.
