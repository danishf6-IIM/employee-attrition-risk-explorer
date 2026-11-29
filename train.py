"""Train and evaluate the Random Forest employee attrition classifier."""

import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import average_precision_score, classification_report, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


ROOT = Path(__file__).parent
DATA_PATH = ROOT / "data" / "employee_attrition.csv"
MODEL_PATH = ROOT / "artifacts" / "attrition_random_forest.joblib"
METRICS_PATH = ROOT / "artifacts" / "metrics.json"
IMPORTANCE_PATH = ROOT / "artifacts" / "feature_importance.csv"
DROP_COLUMNS = ["Attrition", "EmployeeNumber", "EmployeeCount", "Over18", "StandardHours", "Gender"]


def main():
    if not DATA_PATH.exists():
        raise FileNotFoundError("Run `python download_data.py` before training the model.")

    data = pd.read_csv(DATA_PATH)
    target = data["Attrition"].eq("Yes").astype(int)
    features = data.drop(columns=DROP_COLUMNS)
    numeric_columns = features.select_dtypes(include="number").columns.tolist()
    categorical_columns = [column for column in features.columns if column not in numeric_columns]

    preprocessor = ColumnTransformer(
        transformers=[
            ("numeric", Pipeline([("imputer", SimpleImputer(strategy="median"))]), numeric_columns),
            (
                "categorical",
                Pipeline([
                    ("imputer", SimpleImputer(strategy="most_frequent")),
                    ("one_hot", OneHotEncoder(handle_unknown="ignore")),
                ]),
                categorical_columns,
            ),
        ]
    )
    model = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            (
                "classifier",
                RandomForestClassifier(
                    n_estimators=500,
                    min_samples_leaf=3,
                    max_features="sqrt",
                    class_weight="balanced",
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )
    x_train, x_test, y_train, y_test = train_test_split(
        features, target, test_size=0.3, stratify=target, random_state=42
    )
    model.fit(x_train, y_train)
    probabilities = model.predict_proba(x_test)[:, 1]
    predictions = (probabilities >= 0.5).astype(int)

    metrics = {
        "dataset_rows": len(data),
        "attrition_rate": round(float(target.mean()), 4),
        "train_rows": len(x_train),
        "test_rows": len(x_test),
        "train_test_split": "70/30 stratified",
        "roc_auc": round(float(roc_auc_score(y_test, probabilities)), 4),
        "average_precision": round(float(average_precision_score(y_test, probabilities)), 4),
        "classification_report": classification_report(y_test, predictions, output_dict=True),
    }
    feature_names = model.named_steps["preprocessor"].get_feature_names_out()
    importances = model.named_steps["classifier"].feature_importances_
    feature_importance = pd.DataFrame({"feature": feature_names, "importance": importances})
    feature_importance = feature_importance.sort_values("importance", ascending=False)

    MODEL_PATH.parent.mkdir(exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2) + "\n")
    feature_importance.to_csv(IMPORTANCE_PATH, index=False)
    print(json.dumps({key: metrics[key] for key in ["dataset_rows", "attrition_rate", "roc_auc", "average_precision"]}))


if __name__ == "__main__":
    main()
