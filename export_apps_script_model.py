"""Export every classifier in the comparison study for browser-local scoring."""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.inspection import permutation_importance
from sklearn.metrics import average_precision_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier


ROOT = Path(__file__).parent
DATA_PATH = ROOT / "data" / "employee_attrition.csv"
COMPARISON_PATH = ROOT / "artifacts" / "classifier_comparison.json"
HYBRID_PATH = ROOT / "artifacts" / "attrition_logistic_svm_hybrid.joblib"
HYBRID_STUDY_PATH = ROOT / "artifacts" / "hybrid_model_study.json"
MODEL_HTML_PATH = ROOT / "apps_script_attrition" / "Model.html"
PORTFOLIO_HTML_PATH = ROOT / "apps_script_attrition" / "Portfolio.html"
DROP_COLUMNS = ["Attrition", "EmployeeNumber", "EmployeeCount", "Over18", "StandardHours", "Gender", "Age"]


def build_preprocessor(numeric_columns, categorical_columns):
    return ColumnTransformer([
        ("numeric", Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scale", StandardScaler()),
        ]), numeric_columns),
        ("categorical", Pipeline([
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("one_hot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]), categorical_columns),
    ], sparse_threshold=0)


def export_schema(preprocessor):
    numeric_columns = list(preprocessor.transformers_[0][2])
    categorical_columns = list(preprocessor.transformers_[1][2])
    numeric_pipeline = preprocessor.named_transformers_["numeric"]
    categorical_pipeline = preprocessor.named_transformers_["categorical"]
    return {
        "numeric_columns": numeric_columns,
        "numeric_medians": numeric_pipeline.named_steps["imputer"].statistics_.tolist(),
        "numeric_mean": numeric_pipeline.named_steps["scale"].mean_.tolist(),
        "numeric_scale": numeric_pipeline.named_steps["scale"].scale_.tolist(),
        "categorical_columns": categorical_columns,
        "categories": {
            column: [str(value) for value in values]
            for column, values in zip(categorical_columns, categorical_pipeline.named_steps["one_hot"].categories_)
        },
    }


def export_tree(tree):
    values = tree.value
    return {
        "left": tree.children_left.tolist(),
        "right": tree.children_right.tolist(),
        "feature": tree.feature.tolist(),
        "threshold": [float(value) for value in tree.threshold],
        "probability": [float(value[0][1] / value[0].sum()) for value in values],
    }


def export_svm(classifier):
    payload = {
        "gamma": float(classifier._gamma),
        "supportVectors": classifier.support_vectors_.tolist(),
        "dualCoef": classifier.dual_coef_[0].tolist(),
        "intercept": float(classifier.intercept_[0]),
    }
    if len(classifier.probA_):
        payload.update({"probA": float(classifier.probA_[0]), "probB": float(classifier.probB_[0])})
    return payload


def export_classifier(name, pipeline):
    classifier = pipeline.named_steps["classifier"]
    payload = {"name": name, "schema": export_schema(pipeline.named_steps["preprocessor"])}
    if isinstance(classifier, LogisticRegression):
        payload.update({"kind": "logistic", "coef": classifier.coef_[0].tolist(), "intercept": float(classifier.intercept_[0])})
    elif isinstance(classifier, DecisionTreeClassifier):
        payload.update({"kind": "tree", "tree": export_tree(classifier.tree_)})
    elif isinstance(classifier, RandomForestClassifier):
        payload.update({"kind": "forest", "trees": [export_tree(estimator.tree_) for estimator in classifier.estimators_]})
    elif isinstance(classifier, SVC):
        payload.update({"kind": "svm", **export_svm(classifier)})
    else:
        raise TypeError(f"Unsupported classifier: {type(classifier)!r}")
    return payload


def hybrid_probabilities(hybrid, features):
    return (
        hybrid["logistic_weight"] * hybrid["logistic_model"].predict_proba(features)[:, 1]
        + hybrid["svm_weight"] * hybrid["svm_model"].predict_proba(features)[:, 1]
    )


def hybrid_importance(hybrid, features, target):
    baseline = average_precision_score(target, hybrid_probabilities(hybrid, features))
    generator = np.random.default_rng(42)
    rows = []
    for column in features.columns:
        decreases = []
        for _ in range(10):
            permuted = features.copy()
            permuted[column] = generator.permutation(permuted[column].to_numpy())
            decreases.append(baseline - average_precision_score(target, hybrid_probabilities(hybrid, permuted)))
        rows.append({"attribute": column, "average_precision_decrease": float(np.mean(decreases))})
    ranking = pd.DataFrame(rows).sort_values("average_precision_decrease", ascending=False)
    return {
        "highest": ranking.head(5).round(4).to_dict(orient="records"),
        "lowest": ranking.tail(5).sort_values("average_precision_decrease").round(4).to_dict(orient="records"),
    }


def export_hybrid(hybrid):
    logistic = hybrid["logistic_model"]
    calibrated_svm = hybrid["svm_model"].named_steps["classifier"]
    return {
        "name": "Hybrid (Logistic + Calibrated SVM)",
        "kind": "hybrid",
        "schema": export_schema(logistic.named_steps["preprocessor"]),
        "logistic": export_classifier("Logistic Regression", logistic),
        "calibratedSvm": [
            {
                **export_svm(member.estimator),
                "probA": float(member.calibrators[0].a_),
                "probB": float(member.calibrators[0].b_),
            }
            for member in calibrated_svm.calibrated_classifiers_
        ],
        "weights": {
            "logistic": hybrid["logistic_weight"],
            "calibratedSvm": hybrid["svm_weight"],
        },
    }


def portfolio(probabilities, data):
    bands = {
        "Critical": probabilities >= 0.75,
        "High": (probabilities >= 0.50) & (probabilities < 0.75),
        "Medium": (probabilities >= 0.25) & (probabilities < 0.50),
        "Low": probabilities < 0.25,
    }
    return {
        "workforceSize": int(len(data)),
        "averagePredictedRisk": round(float(probabilities.mean() * 100), 1),
        "highPriorityCount": int((probabilities >= 0.50).sum()),
        "highPriorityPercent": round(float((probabilities >= 0.50).mean() * 100), 1),
        "bands": {name: {"count": int(mask.sum()), "percent": round(float(mask.mean() * 100), 1)} for name, mask in bands.items()},
    }


def main():
    data = pd.read_csv(DATA_PATH)
    target = data["Attrition"].eq("Yes").astype(int)
    features = data.drop(columns=DROP_COLUMNS)
    numeric_columns = features.select_dtypes(include="number").columns.tolist()
    categorical_columns = [column for column in features.columns if column not in numeric_columns]
    x_train, x_test, y_train, y_test = train_test_split(features, target, test_size=0.3, stratify=target, random_state=42)
    classifiers = {
        "Logistic Regression": LogisticRegression(class_weight="balanced", solver="liblinear", max_iter=3000, random_state=42),
        "Decision Tree": DecisionTreeClassifier(class_weight="balanced", min_samples_leaf=5, random_state=42),
        "Random Forest": RandomForestClassifier(n_estimators=500, min_samples_leaf=3, max_features="sqrt", class_weight="balanced", random_state=42, n_jobs=-1),
        "SVM (RBF)": SVC(kernel="rbf", class_weight="balanced", probability=True, random_state=42),
    }
    exports, portfolios, importance_by_classifier = {}, {}, {}
    for name, classifier in classifiers.items():
        pipeline = Pipeline([("preprocessor", build_preprocessor(numeric_columns, categorical_columns)), ("classifier", classifier)])
        pipeline.fit(x_train, y_train)
        exports[name] = export_classifier(name, pipeline)
        portfolios[name] = portfolio(pipeline.predict_proba(features)[:, 1], data)
        importance = permutation_importance(
            pipeline, x_test, y_test, scoring="average_precision", n_repeats=10, random_state=42, n_jobs=1
        )
        ranking = pd.DataFrame({
            "attribute": features.columns,
            "average_precision_decrease": importance.importances_mean,
        }).sort_values("average_precision_decrease", ascending=False)
        importance_by_classifier[name] = {
            "highest": ranking.head(5).round(4).to_dict(orient="records"),
            "lowest": ranking.tail(5).sort_values("average_precision_decrease").round(4).to_dict(orient="records"),
        }

    comparison = json.loads(COMPARISON_PATH.read_text())
    hybrid = joblib.load(HYBRID_PATH)
    hybrid_study = json.loads(HYBRID_STUDY_PATH.read_text())
    hybrid_name = "Hybrid (Logistic + Calibrated SVM)"
    hybrid_results = hybrid_study["held_out_test_results"]["hybrid"]
    hybrid_metrics = {"model": hybrid_name, **{f"test_{key}": value for key, value in hybrid_results.items()}}
    hybrid_metrics.update({f"cv_{key}_mean": None for key in hybrid_results})
    hybrid_metrics.update({f"cv_{key}_std": None for key in hybrid_results})
    hybrid_metrics["fit_seconds"] = None
    exports[hybrid_name] = export_hybrid(hybrid)
    portfolios[hybrid_name] = portfolio(hybrid_probabilities(hybrid, features), data)
    importance_by_classifier[hybrid_name] = hybrid_importance(hybrid, x_test, y_test)
    payload = {
        "recommendedClassifier": hybrid_name,
        "metrics": [hybrid_metrics, *comparison["results"]],
        "models": exports,
        "importanceByClassifier": importance_by_classifier,
    }
    MODEL_HTML_PATH.write_text(f"<script>window.ATTRITION_MODEL={json.dumps(payload, separators=(',', ':'))};</script>\n")
    PORTFOLIO_HTML_PATH.write_text(f"<script>window.ATTRITION_PORTFOLIO={json.dumps(portfolios, separators=(',', ':'))};</script>\n")
    print(f"Exported {len(exports)} classifiers to {MODEL_HTML_PATH}")


if __name__ == "__main__":
    main()
