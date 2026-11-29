"""Compare full and reduced Logistic Regression models without using test data for selection."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from analyze_features import DATA_PATH, DROP_COLUMNS, build_preprocessor, logistic_model, metric_summary


ROOT = Path(__file__).parent
ARTIFACTS = ROOT / "artifacts"
CSV_PATH = ARTIFACTS / "reduced_attribute_comparison.csv"
JSON_PATH = ARTIFACTS / "reduced_attribute_comparison.json"


def fit_and_evaluate(x_train, y_train, x_test, y_test):
    numeric = x_train.select_dtypes(include="number").columns.tolist()
    categorical = [column for column in x_train.columns if column not in numeric]
    model = Pipeline([
        ("preprocessor", build_preprocessor(numeric, categorical)),
        ("classifier", logistic_model()),
    ])
    model.fit(x_train, y_train)
    scores = model.predict_proba(x_test)[:, 1]
    return model, metric_summary(y_test, scores, model.predict(x_test))


def main():
    np.seterr(over="ignore", divide="ignore", invalid="ignore")
    data = pd.read_csv(DATA_PATH)
    target = data["Attrition"].eq("Yes").astype(int)
    features = data.drop(columns=DROP_COLUMNS)
    x_train, x_test, y_train, y_test = train_test_split(
        features, target, test_size=0.3, stratify=target, random_state=42
    )

    # This split is used only to choose weak attributes; the final test set remains untouched.
    x_rank_train, x_rank_validation, y_rank_train, y_rank_validation = train_test_split(
        x_train, y_train, test_size=0.2, stratify=y_train, random_state=42
    )
    ranking_model, _ = fit_and_evaluate(
        x_rank_train, y_rank_train, x_rank_validation, y_rank_validation
    )
    ranking = permutation_importance(
        ranking_model,
        x_rank_validation,
        y_rank_validation,
        scoring="average_precision",
        n_repeats=20,
        random_state=42,
        n_jobs=1,
    )
    weak_attributes = pd.DataFrame({
        "attribute": x_rank_validation.columns,
        "average_precision_decrease": ranking.importances_mean,
    }).sort_values("average_precision_decrease")
    weakest_three = weak_attributes.head(3)["attribute"].tolist()
    weakest_six = weak_attributes.head(6)["attribute"].tolist()

    variants = {
        "All attributes": [],
        "Drop weakest 3": weakest_three,
        "Drop weakest 6": weakest_six,
    }
    rows = []
    for name, removed in variants.items():
        model, metrics = fit_and_evaluate(
            x_train.drop(columns=removed),
            y_train,
            x_test.drop(columns=removed),
            y_test,
        )
        rows.append({"model_variant": name, "removed_attributes": ", ".join(removed) or "None", **metrics})

    comparison = pd.DataFrame(rows)
    ARTIFACTS.mkdir(exist_ok=True)
    comparison.to_csv(CSV_PATH, index=False)
    payload = {
        "design": {
            "selection": "Weak attributes identified by 20-repeat permutation importance on an internal validation split of the 70% training partition.",
            "evaluation": "All variants trained on the full 70% training partition and evaluated once on the untouched 30% test partition.",
            "selection_metric": "Average Precision",
        },
        "weakest_three": weakest_three,
        "weakest_six": weakest_six,
        "results": comparison.to_dict(orient="records"),
    }
    JSON_PATH.write_text(json.dumps(payload, indent=2) + "\n")
    print(f"Weakest 3 from training-only selection: {weakest_three}")
    print(f"Weakest 6 from training-only selection: {weakest_six}")
    print(comparison.to_string(index=False))


if __name__ == "__main__":
    main()
