"""Optional LLM explanations for approved aggregate attrition results only.

This module deliberately rejects person-level inputs, risk scores, and employee
identifiers. The LLM is an explanation assistant, never a scoring model.
"""

import json
import os
from urllib import request


DEFAULT_MODEL = "gpt-4.1-mini"
FORBIDDEN_KEYS = {
    "employee_id",
    "employeenumber",
    "name",
    "email",
    "risk",
    "risk_score",
    "prediction",
    "probability",
}


def build_aggregate_prompt(summary):
    """Build a constrained prompt from aggregate, human-reviewed findings."""
    normalized_keys = {str(key).lower() for key in summary}
    blocked = normalized_keys & FORBIDDEN_KEYS
    if blocked:
        raise ValueError(
            "LLM summaries must be aggregate only; remove: " + ", ".join(sorted(blocked))
        )

    findings = json.dumps(summary, indent=2, sort_keys=True)
    return f"""You explain approved aggregate findings from a synthetic employee-attrition
coursework study. Use neutral, concise language for workforce planning.

Rules:
- Do not infer an individual's intent, performance, or cause of attrition.
- Do not recommend hiring, firing, pay, promotion, discipline, or other employment actions.
- Do not invent figures or facts beyond the supplied findings.
- Describe patterns as associations in a synthetic dataset, not causal conclusions.
- Suggest only voluntary, aggregate follow-up questions for human review.

Approved aggregate findings:
{findings}
"""


def explain_aggregate_findings(summary, model=DEFAULT_MODEL):
    """Call the OpenAI Responses API when OPENAI_API_KEY is configured.

    This is intentionally optional so the coursework model comparison is
    reproducible without an API account or employee-data transfer.
    """
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("Set OPENAI_API_KEY to enable optional LLM explanations.")

    payload = json.dumps({"model": model, "input": build_aggregate_prompt(summary)}).encode()
    api_request = request.Request(
        "https://api.openai.com/v1/responses",
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with request.urlopen(api_request, timeout=30) as response:
        result = json.load(response)
    return result["output"][0]["content"][0]["text"]
