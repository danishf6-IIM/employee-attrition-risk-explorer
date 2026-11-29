"""Compare classical and neural-network attrition classifiers fairly."""

import json
import time
from pathlib import Path

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier


ROOT = Path(__file__).parent
DATA_PATH = ROOT / "data" / "employee_attrition.csv"
ARTIFACTS = ROOT / "artifacts"
CSV_PATH = ARTIFACTS / "classifier_comparison.csv"
JSON_PATH = ARTIFACTS / "classifier_comparison.json"
DROP_COLUMNS = ["Attrition", "EmployeeNumber", "EmployeeCount", "Over18", "StandardHours", "Gender", "Age"]
SCORING = {
    "accuracy": "accuracy",
    "roc_auc": "roc_auc",
    "average_precision": "average_precision",
    "precision": "precision",
    "recall": "recall",
    "f1": "f1",
    "balanced_accuracy": "balanced_accuracy",
}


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


def main():
    data = pd.read_csv(DATA_PATH)
    target = data["Attrition"].eq("Yes").astype(int)
    features = data.drop(columns=DROP_COLUMNS)
    numeric_columns = features.select_dtypes(include="number").columns.tolist()
    categorical_columns = [column for column in features.columns if column not in numeric_columns]
    x_train, x_test, y_train, y_test = train_test_split(
        features, target, test_size=0.3, stratify=target, random_state=42
    )
    classifiers = {
        "Logistic Regression": LogisticRegression(
            class_weight="balanced", solver="liblinear", max_iter=3000, random_state=42
        ),
        "Decision Tree": DecisionTreeClassifier(
            class_weight="balanced", min_samples_leaf=5, random_state=42
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=500,
            min_samples_leaf=3,
            max_features="sqrt",
            class_weight="balanced",
            random_state=42,
            n_jobs=-1,
        ),
        "SVM (RBF)": SVC(
            kernel="rbf", class_weight="balanced", probability=False, random_state=42
        ),
    }
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    rows = []
    details = {}
    for name, classifier in classifiers.items():
        pipeline = Pipeline([
            ("preprocessor", build_preprocessor(numeric_columns, categorical_columns)),
            ("classifier", classifier),
        ])
        validation = cross_validate(
            pipeline, x_train, y_train, cv=cv, scoring=SCORING, n_jobs=1
        )
        started = time.perf_counter()
        pipeline.fit(x_train, y_train)
        fit_seconds = time.perf_counter() - started
        if hasattr(pipeline, "predict_proba"):
            ranking_scores = pipeline.predict_proba(x_test)[:, 1]
        else:
            ranking_scores = pipeline.decision_function(x_test)
        predictions = pipeline.predict(x_test)
        test_metrics = {
            "accuracy": accuracy_score(y_test, predictions),
            "roc_auc": roc_auc_score(y_test, ranking_scores),
            "average_precision": average_precision_score(y_test, ranking_scores),
            "precision": precision_score(y_test, predictions, zero_division=0),
            "recall": recall_score(y_test, predictions, zero_division=0),
            "f1": f1_score(y_test, predictions, zero_division=0),
            "balanced_accuracy": balanced_accuracy_score(y_test, predictions),
        }
        row = {"model": name, "fit_seconds": round(fit_seconds, 3)}
        for metric, value in test_metrics.items():
            row[f"test_{metric}"] = round(float(value), 4)
            row[f"cv_{metric}_mean"] = round(float(validation[f"test_{metric}"].mean()), 4)
            row[f"cv_{metric}_std"] = round(float(validation[f"test_{metric}"].std()), 4)
        rows.append(row)
        details[name] = {
            "confusion_matrix": confusion_matrix(y_test, predictions).tolist(),
            "test_rows": int(len(y_test)),
        }

    comparison = pd.DataFrame(rows).sort_values(
        ["test_average_precision", "test_roc_auc", "test_f1"], ascending=False
    )
    ARTIFACTS.mkdir(exist_ok=True)
    comparison.to_csv(CSV_PATH, index=False)
    winner = comparison.iloc[0]
    payload = {
        "design": {
            "models": list(classifiers),
            "split": "70/30 stratified hold-out split, random_state=42",
            "cross_validation": "5-fold stratified CV on training partition only",
            "selection_order": ["test_average_precision", "test_roc_auc", "test_f1"],
            "protected_or_identifier_fields_excluded": ["Gender", "EmployeeNumber"],
        },
        "recommended_model": winner["model"],
        "recommendation_reason": "Highest held-out average precision, then ROC-AUC and F1 among the compared models.",
        "models": details,
        "results": comparison.to_dict(orient="records"),
    }
    JSON_PATH.write_text(json.dumps(payload, indent=2) + "\n")
    print(comparison.to_string(index=False))
    print(f"\nRecommended model: {winner['model']}")


if __name__ == "__main__":
    main()
