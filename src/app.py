"""
AI Mentor prototype - main entry point.

Usage:
    python src/app.py                # runs the 3 built-in demo ideas
    python src/app.py "your idea..."  # evaluate a single idea from argv

Set ANTHROPIC_API_KEY in the environment to use the real Claude API.
Without a key, the app automatically falls back to an offline mock
provider so the prototype is runnable with zero setup (see provider.py).
"""

import json
import sys
import time

sys.path.insert(0, __file__.rsplit("/", 1)[0])

from prompts import SYSTEM_PROMPT, build_messages
from provider import get_provider, ProviderError
from schema import validate, SchemaValidationError

MAX_RETRIES = 2


def evaluate_idea(idea: str, provider=None) -> dict:
    """Runs one startup idea through the prompt-engineered pipeline and
    returns a schema-validated dict. Retries once on malformed output -
    this is the cheapest reliability mechanism available without
    fine-tuning or a constrained decoder, and in practice catches the
    rare cases where the model wraps JSON in extra text.
    """
    provider = provider or get_provider()
    messages = build_messages(idea)

    last_error = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            result = provider.generate(SYSTEM_PROMPT, messages)
            return validate(result)
        except (ProviderError, SchemaValidationError, json.JSONDecodeError) as e:
            last_error = e
            time.sleep(0.2)
            continue

    raise RuntimeError(
        f"Failed to get valid structured output after {MAX_RETRIES} attempts: {last_error}"
    )


DEMO_IDEAS = [
    # 1. Reasonably strong idea: clear problem, target user, differentiation, revenue model
    """Many college students miss campus club events because announcements are scattered
    across WhatsApp groups, Instagram stories, and posters that get taken down. We are
    building CampusPulse, a mobile app where college clubs post events to a single
    unified calendar, and students get personalized notifications based on their
    interests (sports, tech, arts). Unlike generic event apps, we integrate directly
    with student ID systems so RSVPs can double as attendance tracking for club
    reports, which clubs currently do manually. We will charge colleges a small annual
    licensing fee per campus rather than charging students, since clubs have budget
    lines for this and students do not. Our first pilot will be our own 15,000-student
    campus, where we already have relationships with 6 club presidents willing to test it.""",
    # 2. Weak / vague idea: no clear differentiation or revenue model
    """We want to build an app that uses AI to help people be more productive. It will
    have to-do lists, reminders, and a chatbot that motivates you every day. Everyone
    struggles with productivity so the market is huge. We think students, professionals,
    and even businesses will want to use it because staying organized is important for
    everyone. The app will be free to use and we will figure out monetization later once
    we have a lot of users. We believe if we build a clean and simple interface, people
    will naturally switch from apps like Notion or Todoist because ours will feel nicer
    and be powered by AI which makes it smarter than existing to-do apps.""",
    # 3. Invalid input: too short / not a real idea, tests the guardrail path
    """AI app for students, will be great, trust me.""",
]


def main():
    if len(sys.argv) > 1:
        ideas = [" ".join(sys.argv[1:])]
    else:
        ideas = DEMO_IDEAS

    provider = get_provider()
    print(f"Using provider: {provider.__class__.__name__}\n")

    for i, idea in enumerate(ideas, 1):
        print(f"{'=' * 70}\nIDEA {i}\n{'=' * 70}")
        print(idea.strip()[:300] + ("..." if len(idea.strip()) > 300 else ""))
        print("\n--- STRUCTURED FEEDBACK ---")
        try:
            result = evaluate_idea(idea, provider=provider)
            print(json.dumps(result, indent=2))
        except RuntimeError as e:
            print(json.dumps({"error": str(e)}, indent=2))
        print()


if __name__ == "__main__":
    main()
