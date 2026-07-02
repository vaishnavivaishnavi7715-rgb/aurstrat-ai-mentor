"""
LLM provider layer.

Two providers are implemented behind one interface (`generate(system, messages)`):

1. AnthropicProvider - calls the real Claude API (free-tier/trial credits
   qualify, no fine-tuning, no infra to run). Used when ANTHROPIC_API_KEY
   is set in the environment.

2. MockProvider - a small deterministic, rule-based stand-in for an LLM.
   It lets the prototype run end-to-end with ZERO API key and ZERO cost,
   which matters for grading/review and for local development. It is NOT
   the recommended production path - it exists purely so this repo is
   runnable out of the box. See README for how to switch to a real key.

This mirrors a common real-world pattern: keep the LLM behind a thin
interface so the provider (or even the whole approach) can be swapped
later without touching business logic - the same reasoning that supports
"prompt engineering now, re-evaluate later" in the ADR.
"""

import json
import os
import random
import re


class ProviderError(Exception):
    pass


def _extract_json(text: str) -> dict:
    """Best-effort extraction of a JSON object from a model response.

    LLMs occasionally wrap JSON in markdown fences or add stray text even
    when instructed not to. This is the "safety net" referenced in the ADR
    instead of relying on the prompt alone.
    """
    text = text.strip()
    text = re.sub(r"^```(json)?", "", text.strip())
    text = re.sub(r"```$", "", text.strip())
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ProviderError(f"No JSON object found in model output: {text[:200]}")
    return json.loads(match.group(0))


class AnthropicProvider:
    """Calls the real Anthropic Messages API."""

    def __init__(self, model: str = "claude-3-5-haiku-20241022"):
        self.api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ProviderError("ANTHROPIC_API_KEY not set")
        self.model = model

    def generate(self, system: str, messages: list, max_tokens: int = 1000) -> dict:
        import urllib.request

        payload = {
            "model": self.model,
            "max_tokens": max_tokens,
            "system": system,
            "messages": messages,
            "temperature": 0.2,  # low temperature: we want a consistent rubric, not creativity
        }
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "content-type": "application/json",
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        text_blocks = [b["text"] for b in data.get("content", []) if b.get("type") == "text"]
        raw_text = "\n".join(text_blocks)
        return _extract_json(raw_text)


class MockProvider:
    """Deterministic offline stand-in used when no API key is configured.

    Applies a small heuristic rubric so scores are *plausible* and vary by
    input, purely so the prototype is runnable/demoable without any cost
    or network access. This is explicitly NOT the recommended approach for
    real use (see Failure Analysis in the ADR).
    """

    KEYWORD_SCORES = {
        "problem_clarity": ["problem", "struggle", "pain", "difficult", "need", "issue"],
        "market_definition": ["students", "users", "customers", "market", "college", "small businesses", "teachers"],
        "differentiation": ["unlike", "unique", "different", "first", "instead of", "compared to", "no existing"],
        "feasibility": ["app", "platform", "website", "mobile", "simple", "mvp", "prototype"],
        "business_model": ["subscription", "revenue", "pay", "fee", "commission", "freemium", "monetize", "pricing"],
    }

    def generate(self, system: str, messages: list, max_tokens: int = 1000) -> dict:
        raw = messages[0]["content"]
        # The user message is built from USER_PROMPT_TEMPLATE, which wraps the
        # idea in START/END markers - pull the actual idea text back out so
        # word-count / keyword heuristics run on the idea, not the template.
        match = re.search(
            r"--- STARTUP IDEA START ---\s*(.*?)\s*--- STARTUP IDEA END ---",
            raw,
            re.DOTALL,
        )
        idea = match.group(1).strip() if match else raw
        idea_lower = idea.lower()

        word_count = len(idea.split())
        if word_count < 15:
            return {
                "is_valid_input": False,
                "viability_score": 0,
                "score_breakdown": {
                    "problem_clarity": 0, "market_definition": 0,
                    "differentiation": 0, "feasibility": 0, "business_model": 0,
                },
                "strengths": [],
                "key_risks": ["Submitted text is too short to evaluate as a startup idea (fewer than 15 words)."],
                "recommendations": [
                    "Resubmit with a clear description of the problem being solved.",
                    "Include who the target customer is and how the product makes money.",
                ],
            }

        rng = random.Random(hash(idea_lower) % (2**32))
        breakdown = {}
        for criterion, keywords in self.KEYWORD_SCORES.items():
            hits = sum(1 for kw in keywords if kw in idea_lower)
            base = min(20, 8 + hits * 4)
            noise = rng.randint(-2, 2)
            breakdown[criterion] = max(0, min(20, base + noise))

        score = sum(breakdown.values())

        strengths = []
        if breakdown["problem_clarity"] >= 14:
            strengths.append("The problem being solved is stated clearly and feels grounded in a real pain point.")
        if breakdown["market_definition"] >= 14:
            strengths.append("The target user group is identifiable rather than 'everyone'.")
        if breakdown["differentiation"] >= 14:
            strengths.append("There is an attempt to explain what makes this different from existing options.")
        if not strengths:
            strengths.append("The idea is written in a way that is easy to understand at a high level.")

        risks = []
        if breakdown["business_model"] < 12:
            risks.append("No clear monetization path is described - it's unclear how this idea generates revenue.")
        if breakdown["differentiation"] < 12:
            risks.append("The idea does not explain why users would switch from existing alternatives.")
        if breakdown["feasibility"] < 12:
            risks.append("Scope looks large for a small student team to build within a short MVP timeline.")
        if not risks:
            risks.append("Execution risk: even well-scoped ideas commonly underestimate distribution/customer acquisition effort.")

        recommendations = [
            "Talk to 10 potential users this week and rewrite the problem statement using their exact words.",
            "Define one specific revenue mechanism (subscription, commission, one-time fee) and a rough price point.",
        ]

        return {
            "is_valid_input": True,
            "viability_score": score,
            "score_breakdown": breakdown,
            "strengths": strengths,
            "key_risks": risks,
            "recommendations": recommendations,
        }


def get_provider():
    """Returns AnthropicProvider if a key is configured, else MockProvider.

    This one function is the entire "swap the brain" surface area of the
    app - everything else (prompts, API route, validation) is unaffected
    by which provider is active.
    """
    if os.environ.get("ANTHROPIC_API_KEY"):
        try:
            return AnthropicProvider()
        except ProviderError:
            pass
    return MockProvider()
