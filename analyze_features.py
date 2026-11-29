"""Rank raw attributes and test training-only feature reduction for attrition modeling."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.feature_selection import RFECV
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


ROOT = Path(__file__).parent
DATA_PATH = ROOT / "data" / "employee_attrition.csv"
ARTIFACTS = ROOT / "artifacts"
IMPORTANCE_PATH = ARTIFACTS / "raw_attribute_permutation_importance.csv"
SELECTION_PATH = ARTIFACTS / "feature_selection_study.json"
DROP_COLUMNS = ["Attrition", "EmployeeNumber", "EmployeeCount", "Over18", "StandardHours", "Gender", "Age"]


def build_preprocessor(numeric_columns, categorical_columns):
    return ColumnTransformer(
        transformers=[
            (
                "numeric",
                Pipeline([
                    ("imputer", SimpleImputer(strategy="median")),
                    ("scale", StandardScaler()),
                ]),
                numeric_columns,
            ),
            (
                "categorical",
                Pipeline([
                    ("imputer", SimpleImputer(strategy="most_frequent")),
                    ("one_hot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
                ]),
                categorical_columns,
            ),
        ],
        sparse_threshold=0,
    )


def logistic_model():
    return LogisticRegression(
        class_weight="balanced", solver="liblinear", max_iter=3000, random_state=42
    )


def metric_summary(y_true, scores, predictions):
    return {
        "accuracy": round(float(accuracy_score(y_true, predictions)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, scores)), 4),
        "average_precision": round(float(average_precision_score(y_true, scores)), 4),
        "precision": round(float(precision_score(y_true, predictions, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, predictions, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, predictions, zero_division=0)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, predictions)), 4),
    }


def raw_attribute_for_feature(feature_name, numeric_columns, categorical_columns):
    for column in numeric_columns:
        if feature_name == f"numeric__{column}":
            return column
    for column in categorical_columns:
        if feature_name.startswith(f"categorical__{column}_"):
            return column
    raise ValueError(f"Could not map transformed feature: {feature_name}")


def main():
    np.seterr(over="ignore", divide="ignore", invalid="ignore")
    data = pd.read_csv(DATA_PATH)
    target = data["Attrition"].eq("Yes").astype(int)
    features = data.drop(columns=DROP_COLUMNS)
    numeric_columns = features.select_dtypes(include="number").columns.tolist()
    categorical_columns = [column for column in features.columns if column not in numeric_columns]
    x_train, x_test, y_train, y_test = train_test_split(
        features, target, test_size=0.3, stratify=target, random_state=42
    )

    baseline = Pipeline([
        ("preprocessor", build_preprocessor(numeric_columns, categorical_columns)),
        ("classifier", logistic_model()),
    ])
    baseline.fit(x_train, y_train)
    baseline_scores = baseline.predict_proba(x_test)[:, 1]
    baseline_predictions = baseline.predict(x_test)
    baseline_metrics = metric_summary(y_test, baseline_scores, baseline_predictions)

    permutation = permutation_importance(
        baseline,
        x_test,
        y_test,
        scoring="average_precision",
        n_repeats=20,
        random_state=42,
        n_jobs=1,
    )
    importance = pd.DataFrame({
        "attribute": x_test.columns,
        "average_precision_decrease": permutation.importances_mean,
        "importance_std": permutation.importances_std,
    }).sort_values("average_precision_decrease", ascending=False)
    importance["average_precision_decrease"] = importance["average_precision_decrease"].round(4)
    importance["importance_std"] = importance["importance_std"].round(4)

    preprocessor = build_preprocessor(numeric_columns, categorical_columns)
    train_matrix = preprocessor.fit_transform(x_train)
    test_matrix = preprocessor.transform(x_test)
    feature_names = preprocessor.get_feature_names_out()
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    selector = RFECV(
        estimator=logistic_model(),
        step=1,
        min_features_to_select=5,
        cv=cv,
        scoring="average_precision",
        n_jobs=1,
    )
    selector.fit(train_matrix, y_train)
    reduced_model = logistic_model()
    reduced_model.fit(selector.transform(train_matrix), y_train)
    reduced_scores = reduced_model.predict_proba(selector.transform(test_matrix))[:, 1]
    reduced_predictions = reduced_model.predict(selector.transform(test_matrix))
    reduced_metrics = metric_summary(y_test, reduced_scores, reduced_predictions)

    selected = []
    dropped = []
    for feature_name, keep in zip(feature_names, selector.support_):
        raw_attribute = raw_attribute_for_feature(feature_name, numeric_columns, categorical_columns)
        (selected if keep else dropped).append(raw_attribute)
    selected_attributes = sorted(set(selected))
    dropped_attributes = sorted(set(dropped) - set(selected_attributes))

    ARTIFACTS.mkdir(exist_ok=True)
    importance.to_csv(IMPORTANCE_PATH, index=False)
    payload = {
        "method": {
            "importance": "20-repeat held-out permutation importance scored by Average Precision; reporting only, not used to choose features.",
            "selection": "RFECV on the training partition only using five-fold stratified CV and Average Precision.",
            "test_set": "Same untouched 30% stratified hold-out set used once for baseline and selected-feature evaluation.",
        },
        "baseline_all_attributes": baseline_metrics,
        "selected_feature_model": reduced_metrics,
        "selected_transformed_feature_count": int(selector.n_features_),
        "total_transformed_feature_count": int(len(feature_names)),
        "raw_attributes_retained_in_part_or_full": selected_attributes,
        "raw_attributes_fully_removed": dropped_attributes,
        "top_attributes": importance.head(10).to_dict(orient="records"),
        "lowest_attributes": importance.tail(10).sort_values("average_precision_decrease").to_dict(orient="records"),
    }
    SELECTION_PATH.write_text(json.dumps(payload, indent=2) + "\n")
    print("\nRaw attribute permutation importance (Average Precision decrease):")
    print(importance.to_string(index=False))
    print("\nMetrics:")
    print(json.dumps({"all_attributes": baseline_metrics, "selected_features": reduced_metrics}, indent=2))
    print(
        f"\nRFECV retained {selector.n_features_} of {len(feature_names)} transformed features. "
        f"Fully removed raw attributes: {dropped_attributes or 'None'}"
    )


if __name__ == "__main__":
    main()
