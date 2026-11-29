"""Train and evaluate a leakage-safe Logistic Regression + calibrated SVM hybrid."""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.svm import SVC

from analyze_features import DATA_PATH, DROP_COLUMNS, build_preprocessor, logistic_model


ROOT = Path(__file__).parent
ARTIFACTS = ROOT / "artifacts"
MODEL_PATH = ARTIFACTS / "attrition_logistic_svm_hybrid.joblib"
CSV_PATH = ARTIFACTS / "hybrid_weight_search.csv"
JSON_PATH = ARTIFACTS / "hybrid_model_study.json"


def svm_model():
    return CalibratedClassifierCV(
        estimator=SVC(kernel="rbf", class_weight="balanced", random_state=42),
        method="sigmoid",
        cv=5,
    )


def pipeline_for(classifier, numeric_columns, categorical_columns):
    return Pipeline([
        ("preprocessor", build_preprocessor(numeric_columns, categorical_columns)),
        ("classifier", classifier),
    ])


def metric_summary(y_true, probabilities):
    predictions = (probabilities >= 0.5).astype(int)
    return {
        "accuracy": round(float(accuracy_score(y_true, predictions)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, probabilities)), 4),
        "average_precision": round(float(average_precision_score(y_true, probabilities)), 4),
        "precision": round(float(precision_score(y_true, predictions, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, predictions, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, predictions, zero_division=0)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, predictions)), 4),
    }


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
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    logistic = pipeline_for(logistic_model(), numeric_columns, categorical_columns)
    svm = pipeline_for(svm_model(), numeric_columns, categorical_columns)

    # Out-of-fold probabilities choose the ensemble weight without reading the hold-out test set.
    logistic_oof = cross_val_predict(logistic, x_train, y_train, cv=cv, method="predict_proba", n_jobs=1)[:, 1]
    svm_oof = cross_val_predict(svm, x_train, y_train, cv=cv, method="predict_proba", n_jobs=1)[:, 1]
    weight_rows = []
    for logistic_weight in np.arange(0, 1.01, 0.05):
        probabilities = logistic_weight * logistic_oof + (1 - logistic_weight) * svm_oof
        weight_rows.append({
            "logistic_weight": round(float(logistic_weight), 2),
            "svm_weight": round(float(1 - logistic_weight), 2),
            **metric_summary(y_train, probabilities),
        })
    weight_search = pd.DataFrame(weight_rows).sort_values(
        ["accuracy", "f1", "average_precision", "roc_auc"], ascending=False
    )
    selected = weight_search.iloc[0]
    logistic_weight = float(selected["logistic_weight"])
    svm_weight = float(selected["svm_weight"])

    logistic.fit(x_train, y_train)
    svm.fit(x_train, y_train)
    logistic_test = logistic.predict_proba(x_test)[:, 1]
    svm_test = svm.predict_proba(x_test)[:, 1]
    hybrid_test = logistic_weight * logistic_test + svm_weight * svm_test
    test_results = {
        "logistic_regression": metric_summary(y_test, logistic_test),
        "calibrated_svm": metric_summary(y_test, svm_test),
        "hybrid": metric_summary(y_test, hybrid_test),
    }

    ARTIFACTS.mkdir(exist_ok=True)
    weight_search.to_csv(CSV_PATH, index=False)
    joblib.dump({
        "logistic_model": logistic,
        "svm_model": svm,
        "logistic_weight": logistic_weight,
        "svm_weight": svm_weight,
    }, MODEL_PATH)
    payload = {
        "design": {
            "base_models": ["Logistic Regression", "RBF SVM calibrated with sigmoid calibration"],
            "split": "70/30 stratified hold-out split, random_state=42",
            "weight_selection": "5-fold out-of-fold training probabilities only; selected by accuracy, then F1, Average Precision, and ROC-AUC.",
            "threshold": 0.5,
        },
        "selected_weights": {"logistic_regression": logistic_weight, "calibrated_svm": svm_weight},
        "out_of_fold_selected_hybrid": selected.to_dict(),
        "held_out_test_results": test_results,
    }
    JSON_PATH.write_text(json.dumps(payload, indent=2) + "\n")
    print("Selected weights:", payload["selected_weights"])
    print(json.dumps(test_results, indent=2))


if __name__ == "__main__":
    main()
