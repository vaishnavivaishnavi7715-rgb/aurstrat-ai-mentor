"""
Lightweight schema validation for the AI Mentor output contract.

We deliberately avoid pulling in a heavy validation framework - a plain
function is enough for 8 fields and keeps the "near-zero infra, small
team" constraint honest in the code itself, not just in the report.
"""

REQUIRED_KEYS = {
    "is_valid_input": bool,
    "viability_score": int,
    "score_breakdown": dict,
    "strengths": list,
    "key_risks": list,
    "recommendations": list,
}

BREAKDOWN_KEYS = [
    "problem_clarity",
    "market_definition",
    "differentiation",
    "feasibility",
    "business_model",
]


class SchemaValidationError(Exception):
    pass


def validate(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise SchemaValidationError("Top-level response is not a JSON object")

    for key, expected_type in REQUIRED_KEYS.items():
        if key not in payload:
            raise SchemaValidationError(f"Missing required key: {key}")
        if not isinstance(payload[key], expected_type):
            raise SchemaValidationError(
                f"Key '{key}' expected type {expected_type.__name__}, "
                f"got {type(payload[key]).__name__}"
            )

    for key in BREAKDOWN_KEYS:
        if key not in payload["score_breakdown"]:
            raise SchemaValidationError(f"score_breakdown missing '{key}'")

    if not (0 <= payload["viability_score"] <= 100):
        raise SchemaValidationError("viability_score out of range 0-100")

    if len(payload["recommendations"]) != 2:
        raise SchemaValidationError(
            f"Expected exactly 2 recommendations, got {len(payload['recommendations'])}"
        )

    return payload
