"""Evaluate GPT-5.6 zero-shot probabilities on synthetic held-out attrition rows."""

import argparse
import json
import os
import time
from pathlib import Path
from urllib import error, request

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, average_precision_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split


ROOT = Path(__file__).parent
DATA_PATH = ROOT / "data" / "employee_attrition.csv"
HYBRID_PATH = ROOT / "artifacts" / "attrition_logistic_svm_hybrid.joblib"
OUTPUT_PATH = ROOT / "artifacts" / "gpt_zero_shot_pilot.json"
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
SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {"attrition_probability": {"type": "number", "minimum": 0, "maximum": 1}},
    "required": ["attrition_probability"],
}


def metric_summary(actual, probabilities):
    predicted = (np.asarray(probabilities) >= 0.5).astype(int)
    return {
        "accuracy": round(float(accuracy_score(actual, predicted)), 4),
        "precision": round(float(precision_score(actual, predicted, zero_division=0)), 4),
        "recall": round(float(recall_score(actual, predicted, zero_division=0)), 4),
        "f1": round(float(f1_score(actual, predicted, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(actual, probabilities)), 4),
        "average_precision": round(float(average_precision_score(actual, probabilities)), 4),
    }


def call_gpt(api_key, model, profile):
    user_prompt = json.dumps({"synthetic_employee_record": profile}, separators=(",", ":"))
    payload = {
        "model": model,
        "input": [
            {"role": "system", "content": [{"type": "input_text", "text": SYSTEM_PROMPT}]},
            {"role": "user", "content": [{"type": "input_text", "text": user_prompt}]},
        ],
        "text": {"format": {"type": "json_schema", "name": "attrition_probability", "strict": True, "schema": SCHEMA}},
    }
    api_request = request.Request(
        "https://api.openai.com/v1/responses",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    started = time.perf_counter()
    try:
        with request.urlopen(api_request, timeout=60) as response:
            result = json.load(response)
    except error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"OpenAI API returned HTTP {exc.code}: {detail}") from exc
    probability = float(json.loads(result["output_text"])["attrition_probability"])
    if not 0 <= probability <= 1:
        raise ValueError("GPT returned a probability outside [0, 1].")
    usage = result.get("usage", {})
    return probability, {
        "input_tokens": int(usage.get("input_tokens", 0)),
        "output_tokens": int(usage.get("output_tokens", 0)),
        "latency_seconds": round(time.perf_counter() - started, 3),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="gpt-5.6-terra")
    parser.add_argument("--rows", type=int, default=30)
    parser.add_argument("--input-price-per-million", type=float, default=2.0)
    parser.add_argument("--output-price-per-million", type=float, default=12.0)
    args = parser.parse_args()
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("OPENAI_API_KEY is required and is never written to disk.")

    data = pd.read_csv(DATA_PATH)
    target = data["Attrition"].eq("Yes").astype(int)
    features = data.drop(columns=DROP_COLUMNS)
    _, x_test, _, y_test = train_test_split(features, target, test_size=0.3, stratify=target, random_state=42)
    sample = x_test.loc[:, LLM_FEATURES].head(args.rows)
    actual = y_test.loc[sample.index]
    probabilities, usage_rows = [], []
    for index, row in sample.iterrows():
        profile = {key: (value.item() if isinstance(value, np.generic) else value) for key, value in row.items()}
        probability, usage = call_gpt(api_key, args.model, profile)
        probabilities.append(probability)
        usage_rows.append({"index": int(index), "actual_attrition": int(actual.loc[index]), "probability": probability, **usage})

    hybrid = joblib.load(HYBRID_PATH)
    full_sample = x_test.loc[sample.index]
    hybrid_probabilities = (
        hybrid["logistic_weight"] * hybrid["logistic_model"].predict_proba(full_sample)[:, 1]
        + hybrid["svm_weight"] * hybrid["svm_model"].predict_proba(full_sample)[:, 1]
    )
    input_tokens = sum(row["input_tokens"] for row in usage_rows)
    output_tokens = sum(row["output_tokens"] for row in usage_rows)
    cost_usd = input_tokens / 1_000_000 * args.input_price_per_million + output_tokens / 1_000_000 * args.output_price_per_million
    payload = {
        "study": "Zero-shot GPT comparison on synthetic held-out data; not an employment decision system.",
        "model": args.model,
        "rows": len(sample),
        "pricing_usd_per_million_tokens": {"input": args.input_price_per_million, "output": args.output_price_per_million},
        "token_usage": {"input": input_tokens, "output": output_tokens, "estimated_cost_usd": round(cost_usd, 6)},
        "gpt_metrics": metric_summary(actual, probabilities),
        "hybrid_metrics_on_same_rows": metric_summary(actual, hybrid_probabilities),
        "records": usage_rows,
    }
    OUTPUT_PATH.write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
