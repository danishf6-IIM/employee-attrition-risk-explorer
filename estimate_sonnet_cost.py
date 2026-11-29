"""Estimate claude-sonnet-4-6 token cost without making an API request."""

import json
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split


ROOT = Path(__file__).parent
DATA_PATH = ROOT / "data" / "employee_attrition.csv"
OUTPUT_PATH = ROOT / "artifacts" / "sonnet_zero_shot_cost_estimate.json"
DROP_COLUMNS = ["Attrition", "EmployeeNumber", "EmployeeCount", "Over18", "StandardHours", "Gender"]
LLM_FEATURES = [
    "BusinessTravel", "Department", "DistanceFromHome", "JobRole", "JobSatisfaction",
    "MonthlyIncome", "NumCompaniesWorked", "OverTime", "StockOptionLevel",
    "TotalWorkingYears", "WorkLifeBalance", "YearsAtCompany", "YearsInCurrentRole",
    "YearsSinceLastPromotion",
]
SYSTEM_PROMPT = (
    "You analyse synthetic HR coursework data only. Return the requested JSON only. "
    "Use only supplied fields. Estimate an Attrition=Yes probability between 0 and 1. "
    "Do not infer protected characteristics, make causal claims, or recommend hiring, firing, "
    "promotion, compensation, or disciplinary action."
)
# claude-sonnet-4-6 published standard API pricing (Anthropic pricing page, Nov 2026)
INPUT_PRICE_PER_MILLION = 3.0
OUTPUT_PRICE_PER_MILLION = 15.0
ASSUMED_OUTPUT_TOKENS_PER_ROW = 60
PILOT_ROWS = 30


def main():
    try:
        import tiktoken
    except ImportError as exc:
        raise SystemExit("Install tiktoken first: .venv/bin/pip install tiktoken") from exc

    data = pd.read_csv(DATA_PATH)
    target = data["Attrition"].eq("Yes").astype(int)
    features = data.drop(columns=DROP_COLUMNS)
    _, x_test, _, _ = train_test_split(features, target, test_size=0.3, stratify=target, random_state=42)
    sample = x_test.loc[:, LLM_FEATURES].head(PILOT_ROWS)
    # Anthropic uses its own tokenizer; cl100k_base is a close public approximation.
    encoder = tiktoken.get_encoding("cl100k_base")
    system_tokens = len(encoder.encode(SYSTEM_PROMPT))
    prompt_tokens = []
    for _, row in sample.iterrows():
        profile = {key: (value.item() if hasattr(value, "item") else value) for key, value in row.items()}
        prompt = json.dumps({"synthetic_employee_record": profile}, separators=(",", ":"))
        prompt_tokens.append(system_tokens + len(encoder.encode(prompt)))

    input_tokens = sum(prompt_tokens)
    output_tokens = len(sample) * ASSUMED_OUTPUT_TOKENS_PER_ROW
    pilot_cost = (
        input_tokens / 1_000_000 * INPUT_PRICE_PER_MILLION
        + output_tokens / 1_000_000 * OUTPUT_PRICE_PER_MILLION
    )
    full_holdout_multiplier = 441 / len(sample)
    payload = {
        "model": "claude-sonnet-4-6",
        "method": "Local prompt-token estimate using cl100k_base approximation; no API calls were made.",
        "pricing_usd_per_million_tokens": {
            "input": INPUT_PRICE_PER_MILLION,
            "output": OUTPUT_PRICE_PER_MILLION,
        },
        "assumptions": {
            "pilot_rows": len(sample),
            "held_out_rows": 441,
            "output_tokens_per_row": ASSUMED_OUTPUT_TOKENS_PER_ROW,
            "tokenizer": "cl100k_base approximation (Anthropic tokenizer is proprietary)",
        },
        "pilot_token_estimate": {
            "input": input_tokens,
            "output": output_tokens,
            "estimated_cost_usd": round(pilot_cost, 6),
        },
        "full_holdout_projection": {
            "input_tokens": round(input_tokens * full_holdout_multiplier),
            "output_tokens": round(output_tokens * full_holdout_multiplier),
            "estimated_cost_usd": round(pilot_cost * full_holdout_multiplier, 6),
        },
    }
    OUTPUT_PATH.write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
