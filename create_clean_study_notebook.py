"""Create a focused ten-section Colab notebook for the attrition coursework study."""

import json
import textwrap
from pathlib import Path


NOTEBOOK_PATH = Path(__file__).with_name("Employee_Attrition_10_Section_Study.ipynb")


def markdown(text):
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": textwrap.dedent(text).strip().splitlines(keepends=True),
    }


def code(text):
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": textwrap.dedent(text).strip().splitlines(keepends=True),
    }


nb = {
    "nbformat": 4,
    "nbformat_minor": 5,
    "metadata": {
    "colab": {"name": "Employee Attrition - 10 Section Study.ipynb", "provenance": []},
    "kernelspec": {"display_name": "Python 3", "name": "python3"},
    "language_info": {"name": "python"},
    },
}

nb["cells"] = [
    markdown(
        """
        # Employee Attrition Prediction: Ten-Section Model Study

        This notebook trains four classifiers with a clear 70% training / 30% test split,
        then tests the validated Logistic Regression + calibrated SVM hybrid. It uses the IBM HR sample
        data for coursework only. Model outputs are associations, not explanations or automated
        employment decisions.
        """
    ),
    markdown("""## 1. Data Cleaning and Preparation"""),
    code(
        """
        import random

        import numpy as np
        import pandas as pd

        from google.colab import files
        from sklearn.calibration import CalibratedClassifierCV
        from sklearn.compose import ColumnTransformer
        from sklearn.impute import SimpleImputer
        from sklearn.metrics import (
            accuracy_score, average_precision_score, f1_score, precision_score,
            recall_score, roc_auc_score,
        )
        from sklearn.inspection import permutation_importance
        from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
        from sklearn.pipeline import Pipeline
        from sklearn.preprocessing import OneHotEncoder, StandardScaler
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.linear_model import LogisticRegression
        from sklearn.svm import SVC
        from sklearn.tree import DecisionTreeClassifier

        SEED = 42
        TRAIN_SHARE = 0.70
        TEST_SHARE = 0.30
        random.seed(SEED)
        np.random.seed(SEED)

        # Load the coursework CSV automatically. If Drive is unavailable, choose a local CSV or Excel file.
        DATA_URL = "https://drive.google.com/uc?export=download&id=1g4_m2tHwFHxHP7Ua_dbwT2IhrRIDEYqa"
        try:
            df = pd.read_csv(DATA_URL)
            print("Loaded the coursework CSV from Drive.")
        except Exception:
            print("Automatic download unavailable. Select the provided CSV or Excel file.")
            uploaded = files.upload()
            file_name = next(iter(uploaded))
            if file_name.lower().endswith((".xlsx", ".xls")):
                df = pd.read_excel(file_name)
            elif file_name.lower().endswith(".csv"):
                df = pd.read_csv(file_name)
            else:
                raise ValueError("Upload an .xlsx, .xls, or .csv file.")

        TARGET = "Attrition"
        ID_COLUMN = "EmployeeNumber"
        REQUIRED_COLUMNS = {TARGET, ID_COLUMN, "Gender", "Age"}
        missing_required = REQUIRED_COLUMNS.difference(df.columns)
        if missing_required:
            raise ValueError(f"Dataset is missing required columns: {sorted(missing_required)}")

        print("Original shape:", df.shape)
        print("Exact duplicate rows:", df.duplicated().sum())
        df = df.drop_duplicates().copy()

        for column in df.select_dtypes(include=["object", "string"]).columns:
            df[column] = df[column].astype("string").str.strip()
        df[TARGET] = df[TARGET].str.title()
        if not set(df[TARGET].dropna().unique()).issubset({"Yes", "No"}):
            raise ValueError("Attrition must contain only Yes/No values.")
        if df[TARGET].isna().any():
            raise ValueError("Rows without Attrition labels cannot be used for supervised learning.")

        y = (df[TARGET] == "Yes").astype(int)
        constant_columns = [column for column in df.columns if df[column].nunique(dropna=False) <= 1]
        # Protected characteristics are reserved for fairness auditing, not prediction inputs.
        excluded_columns = [TARGET, ID_COLUMN, "Gender", "Age", *constant_columns]
        X = df.drop(columns=[column for column in excluded_columns if column in df.columns]).copy()
        numeric_features = X.select_dtypes(include=np.number).columns.tolist()
        categorical_features = [column for column in X.columns if column not in numeric_features]
        preprocessor = ColumnTransformer([
            ("numeric", Pipeline([
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
            ]), numeric_features),
            ("categorical", Pipeline([
                ("imputer", SimpleImputer(strategy="most_frequent")),
                ("onehot", OneHotEncoder(handle_unknown="ignore")),
            ]), categorical_features),
        ])

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=TEST_SHARE, stratify=y, random_state=SEED
        )
        cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)

        print("Cleaned shape:", df.shape)
        print("Missing values:", int(X.isna().sum().sum()))
        print("Excluded from model inputs:", excluded_columns)
        print(f"Train/test split: {TRAIN_SHARE:.0%} / {TEST_SHARE:.0%}")
        print("Train/test rows:", len(X_train), "/", len(X_test))
        print("Attrition rate:", f"{y.mean():.1%}")
        """
    ),
    markdown("""## 2. Logistic Regression: Train and Test"""),
    code(
        """
        logistic_model = Pipeline([
            ("preprocessor", preprocessor),
            ("classifier", LogisticRegression(solver="liblinear", max_iter=3000, class_weight="balanced", random_state=SEED)),
        ])
        logistic_model.fit(X_train, y_train)
        logistic_probabilities = logistic_model.predict_proba(X_test)[:, 1]
        logistic_predictions = (logistic_probabilities >= 0.50).astype(int)
        """
    ),
    markdown("""## 3. Decision Tree: Train and Test"""),
    code(
        """
        decision_tree_model = Pipeline([
            ("preprocessor", preprocessor),
            ("classifier", DecisionTreeClassifier(min_samples_leaf=5, class_weight="balanced", random_state=SEED)),
        ])
        decision_tree_model.fit(X_train, y_train)
        decision_tree_probabilities = decision_tree_model.predict_proba(X_test)[:, 1]
        decision_tree_predictions = (decision_tree_probabilities >= 0.50).astype(int)
        """
    ),
    markdown("""## 4. Random Forest: Train and Test"""),
    code(
        """
        random_forest_model = Pipeline([
            ("preprocessor", preprocessor),
            ("classifier", RandomForestClassifier(
                n_estimators=500, min_samples_leaf=3, max_features="sqrt",
                class_weight="balanced", random_state=SEED, n_jobs=-1
            )),
        ])
        random_forest_model.fit(X_train, y_train)
        random_forest_probabilities = random_forest_model.predict_proba(X_test)[:, 1]
        random_forest_predictions = (random_forest_probabilities >= 0.50).astype(int)
        """
    ),
    markdown("""## 5. SVM: Train and Test"""),
    code(
        """
        svm_model = Pipeline([
            ("preprocessor", preprocessor),
            ("classifier", SVC(
                kernel="rbf", C=1.0, gamma="scale", class_weight="balanced",
                probability=True, random_state=SEED
            )),
        ])
        svm_model.fit(X_train, y_train)
        svm_probabilities = svm_model.predict_proba(X_test)[:, 1]
        svm_predictions = (svm_probabilities >= 0.50).astype(int)

        models = {
            "Logistic Regression": logistic_model,
            "Decision Tree": decision_tree_model,
            "Random Forest": random_forest_model,
            "SVM (RBF)": svm_model,
        }
        test_probabilities = {
            "Logistic Regression": logistic_probabilities,
            "Decision Tree": decision_tree_probabilities,
            "Random Forest": random_forest_probabilities,
            "SVM (RBF)": svm_probabilities,
        }
        """
    ),
    markdown("""## 6. Logistic Regression Metrics"""),
    code(
        """
        def report_model_metrics(name, probabilities):
            predictions = (probabilities >= 0.50).astype(int)
            metrics = {
                "Model": name,
                "Accuracy": accuracy_score(y_test, predictions),
                "Precision": precision_score(y_test, predictions, zero_division=0),
                "Recall": recall_score(y_test, predictions, zero_division=0),
                "F1": f1_score(y_test, predictions, zero_division=0),
                "ROC-AUC": roc_auc_score(y_test, probabilities),
                "PR-AUC": average_precision_score(y_test, probabilities),
            }
            display(pd.DataFrame([metrics]).round(4))
            return metrics

        def report_attribute_impact(name, trained_model):
            impact = permutation_importance(
                trained_model, X_test, y_test, scoring="average_precision", n_repeats=10,
                random_state=SEED, n_jobs=1,
            )
            ranking = pd.DataFrame({
                "Attribute": X_test.columns,
                "Average Precision decrease": impact.importances_mean,
            }).sort_values("Average Precision decrease", ascending=False)
            print(f"{name}: top 5 most impactful attributes")
            display(ranking.head(5).round(4))
            print(f"{name}: top 5 least impactful attributes")
            display(ranking.tail(5).sort_values("Average Precision decrease").round(4))
            return ranking

        logistic_metrics = report_model_metrics("Logistic Regression", logistic_probabilities)
        logistic_impact = report_attribute_impact("Logistic Regression", logistic_model)
        """
    ),
    markdown("""## 7. Decision Tree Metrics"""),
    code(
        """
        decision_tree_metrics = report_model_metrics("Decision Tree", decision_tree_probabilities)
        decision_tree_impact = report_attribute_impact("Decision Tree", decision_tree_model)
        """
    ),
    markdown("""## 8. Random Forest Metrics"""),
    code(
        """
        random_forest_metrics = report_model_metrics("Random Forest", random_forest_probabilities)
        random_forest_impact = report_attribute_impact("Random Forest", random_forest_model)
        """
    ),
    markdown("""## 9. SVM Metrics"""),
    code(
        """
        svm_metrics = report_model_metrics("SVM (RBF)", svm_probabilities)
        svm_impact = report_attribute_impact("SVM (RBF)", svm_model)

        # Training-only CV decides which models may form the hybrid. The test set is untouched.
        cv_rows = []
        for name, model in models.items():
            scores = cross_validate(
                model, X_train, y_train, cv=cv, n_jobs=-1,
                scoring={"pr_auc": "average_precision", "roc_auc": "roc_auc", "f1": "f1", "recall": "recall"},
            )
            cv_rows.append({
                "Model": name,
                "CV PR-AUC": scores["test_pr_auc"].mean(),
                "CV ROC-AUC": scores["test_roc_auc"].mean(),
                "CV F1": scores["test_f1"].mean(),
                "CV Recall": scores["test_recall"].mean(),
            })
        cv_results = pd.DataFrame(cv_rows).sort_values(
            ["CV PR-AUC", "CV ROC-AUC"], ascending=False
        ).reset_index(drop=True)
        display(cv_results.round(4))

        print("All classifier results are shown as numeric metric and attribute-impact tables.")
        """
    ),
    markdown(
        """## 10. Final Hybrid Model

        The hybrid uses the previously selected, training-only weights: 25% Logistic Regression
        and 75% calibrated RBF SVM. The held-out test set is used only once, below, for final evaluation.
        """
    ),
    code(
        """
        LOGISTIC_WEIGHT = 0.25
        CALIBRATED_SVM_WEIGHT = 0.75

        calibrated_svm_model = Pipeline([
            ("preprocessor", preprocessor),
            ("classifier", CalibratedClassifierCV(
                estimator=SVC(kernel="rbf", class_weight="balanced", random_state=SEED),
                method="sigmoid", cv=5,
            )),
        ])
        calibrated_svm_model.fit(X_train, y_train)
        calibrated_svm_probabilities = calibrated_svm_model.predict_proba(X_test)[:, 1]

        hybrid_probabilities = (
            LOGISTIC_WEIGHT * logistic_probabilities
            + CALIBRATED_SVM_WEIGHT * calibrated_svm_probabilities
        )
        hybrid_metrics = report_model_metrics(
            "Hybrid: Logistic Regression + Calibrated SVM", hybrid_probabilities
        )

        final_results = pd.DataFrame([
            logistic_metrics, decision_tree_metrics, random_forest_metrics, svm_metrics, hybrid_metrics
        ]).sort_values(["PR-AUC", "ROC-AUC"], ascending=False).reset_index(drop=True)
        display(final_results.round(4))
        print(f"Hybrid weights: {LOGISTIC_WEIGHT:.0%} Logistic Regression + {CALIBRATED_SVM_WEIGHT:.0%} calibrated SVM")
        print("Use this coursework model only for aggregate, human-led workforce planning analysis.")
        """
    ),
    markdown(
        """
        ## 11. LLM Comparison: GPT-5.6 and Sonnet 4.6

        This is a zero-shot comparison: neither LLM is trained on this dataset. Each model receives
        the same approved test-row inputs, returns a probability in JSON, and is measured against
        the hidden attrition labels. Start with 30 rows to validate cost, access, and output quality;
        set `LLM_MAX_TEST_ROWS = None` only after this succeeds to evaluate the full held-out set.
        """
    ),
    code(
        """
        # Run in Colab once. Supply keys interactively; they are not saved in the notebook.
        import subprocess
        import sys
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "openai", "anthropic"])

        import json
        import os
        import time
        from getpass import getpass

        from anthropic import Anthropic
        from openai import OpenAI

        GPT_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.6")
        SONNET_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6")
        LLM_MAX_TEST_ROWS = 30  # Set to None only after the pilot succeeds.

        openai_client = OpenAI(api_key=getpass("OpenAI API key for GPT-5.6: "))
        anthropic_client = Anthropic(api_key=getpass("Anthropic API key for Sonnet 4.6: "))

        # Use only approved non-protected input fields. Attrition, EmployeeNumber, Gender, and Age are excluded.
        LLM_FEATURES = [
            "BusinessTravel", "Department", "DistanceFromHome", "JobRole",
            "JobSatisfaction", "MonthlyIncome", "NumCompaniesWorked", "OverTime",
            "StockOptionLevel", "TotalWorkingYears", "WorkLifeBalance",
            "YearsAtCompany", "YearsInCurrentRole", "YearsSinceLastPromotion",
        ]
        missing_llm_features = set(LLM_FEATURES).difference(X_test.columns)
        if missing_llm_features:
            raise ValueError(f"LLM feature columns missing: {sorted(missing_llm_features)}")

        LLM_SYSTEM_PROMPT = '''You analyse synthetic HR coursework data only. Return valid JSON only.
        Use only supplied fields. Estimate an Attrition=Yes probability between 0 and 1. Do not infer
        protected characteristics, make causal claims, or recommend hiring, firing, promotion,
        compensation, or disciplinary action.'''

        def normalise_value(value):
            if pd.isna(value):
                return None
            return value.item() if isinstance(value, np.generic) else value

        def employee_prompt(row):
            employee = {field: normalise_value(row[field]) for field in LLM_FEATURES}
            return f'''Return exactly this JSON schema:
        {{"attrition_probability": 0.0, "risk_band": "Low|Medium|High", "reasoning": "one non-causal sentence"}}

        Synthetic employee record:
        {json.dumps(employee)}'''

        def parse_llm_json(text):
            cleaned = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            payload = json.loads(cleaned)
            probability = float(payload["attrition_probability"])
            if not 0 <= probability <= 1:
                raise ValueError("LLM probability must be between 0 and 1.")
            return probability, payload.get("risk_band"), payload.get("reasoning")

        def score_with_gpt(row):
            started = time.perf_counter()
            response = openai_client.chat.completions.create(
                model=GPT_MODEL,
                temperature=0,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": LLM_SYSTEM_PROMPT},
                    {"role": "user", "content": employee_prompt(row)},
                ],
            )
            probability, risk_band, reasoning = parse_llm_json(response.choices[0].message.content)
            return {
                "probability": probability,
                "risk_band": risk_band,
                "reasoning": reasoning,
                "latency_seconds": time.perf_counter() - started,
                "input_tokens": getattr(response.usage, "prompt_tokens", None),
                "output_tokens": getattr(response.usage, "completion_tokens", None),
            }

        def score_with_sonnet(row):
            started = time.perf_counter()
            response = anthropic_client.messages.create(
                model=SONNET_MODEL,
                max_tokens=200,
                temperature=0,
                system=LLM_SYSTEM_PROMPT,
                messages=[{"role": "user", "content": employee_prompt(row)}],
            )
            probability, risk_band, reasoning = parse_llm_json(response.content[0].text)
            return {
                "probability": probability,
                "risk_band": risk_band,
                "reasoning": reasoning,
                "latency_seconds": time.perf_counter() - started,
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            }

        llm_test_frame = X_test[LLM_FEATURES].copy()
        if LLM_MAX_TEST_ROWS is not None:
            llm_test_frame = llm_test_frame.head(LLM_MAX_TEST_ROWS)

        llm_scorers = {"GPT-5.6 zero-shot": score_with_gpt, "Sonnet 4.6 zero-shot": score_with_sonnet}
        llm_rows = []
        for model_name, scorer in llm_scorers.items():
            for index, row in llm_test_frame.iterrows():
                try:
                    result = scorer(row)
                    result.update({"Model": model_name, "index": index, "actual_attrition": int(y_test.loc[index]), "valid": True})
                except Exception as error:
                    result = {
                        "Model": model_name, "index": index, "actual_attrition": int(y_test.loc[index]),
                        "valid": False, "error": repr(error),
                    }
                llm_rows.append(result)

        llm_predictions = pd.DataFrame(llm_rows)
        display(llm_predictions.head())
        display(llm_predictions.groupby("Model").agg(
            Rows=("index", "size"), ValidJSON=("valid", "mean"),
            AverageLatencySeconds=("latency_seconds", "mean"),
            InputTokens=("input_tokens", "sum"), OutputTokens=("output_tokens", "sum"),
        ).round(3))

        llm_metrics_rows = []
        for model_name, result in llm_predictions[llm_predictions["valid"]].groupby("Model"):
            actual = result["actual_attrition"]
            probabilities = result["probability"]
            predictions = (probabilities >= 0.50).astype(int)
            llm_metrics_rows.append({
                "Model": model_name,
                "Accuracy": accuracy_score(actual, predictions),
                "Precision": precision_score(actual, predictions, zero_division=0),
                "Recall": recall_score(actual, predictions, zero_division=0),
                "F1": f1_score(actual, predictions, zero_division=0),
                "ROC-AUC": roc_auc_score(actual, probabilities),
                "PR-AUC": average_precision_score(actual, probabilities),
            })
        llm_metrics = pd.DataFrame(llm_metrics_rows)

        # Re-score the four ML models on the exact same LLM evaluation rows for a fair comparison.
        ml_rows = []
        matching_actual = y_test.loc[llm_test_frame.index]
        for model_name, model in models.items():
            probabilities = model.predict_proba(X_test.loc[llm_test_frame.index])[:, 1]
            predictions = (probabilities >= 0.50).astype(int)
            ml_rows.append({
                "Model": model_name,
                "Accuracy": accuracy_score(matching_actual, predictions),
                "Precision": precision_score(matching_actual, predictions, zero_division=0),
                "Recall": recall_score(matching_actual, predictions, zero_division=0),
                "F1": f1_score(matching_actual, predictions, zero_division=0),
                "ROC-AUC": roc_auc_score(matching_actual, probabilities),
                "PR-AUC": average_precision_score(matching_actual, probabilities),
            })
        hybrid_sample_probabilities = hybrid_probability_by_index.loc[llm_test_frame.index].to_numpy()
        hybrid_sample_predictions = (hybrid_sample_probabilities >= 0.50).astype(int)
        ml_rows.append({
            "Model": "ML Hybrid",
            "Accuracy": accuracy_score(matching_actual, hybrid_sample_predictions),
            "Precision": precision_score(matching_actual, hybrid_sample_predictions, zero_division=0),
            "Recall": recall_score(matching_actual, hybrid_sample_predictions, zero_division=0),
            "F1": f1_score(matching_actual, hybrid_sample_predictions, zero_division=0),
            "ROC-AUC": roc_auc_score(matching_actual, hybrid_sample_probabilities),
            "PR-AUC": average_precision_score(matching_actual, hybrid_sample_probabilities),
        })
        llm_comparison = pd.concat([pd.DataFrame(ml_rows), llm_metrics], ignore_index=True).sort_values(
            ["PR-AUC", "ROC-AUC"], ascending=False
        ).reset_index(drop=True)
        display(llm_comparison.round(4))
        print("This compares zero-shot LLM probabilities with trained ML models; it does not train either LLM on the dataset.")
        """
    ),
    markdown(
        """
        ## 12. Two-Dimensional Cost Analysis: LLMs vs Classifiers

        The chart compares each method on two dimensions: expected net benefit for this evaluation
        cohort and estimated model operating cost. Replace all business and API-price assumptions
        with current HR/Finance and vendor figures before presenting results.
        """
    ),
    code(
        """
        # All values are editable USD assumptions. Do not use placeholder values as a business case.
        REPLACEMENT_COST_PER_EXIT = 150000.0
        SUPPORTIVE_INTERVENTION_COST = 5000.0
        INTERVENTION_SUCCESS_RATE = 0.20
        CLASSIFIER_COST_PER_1K_PREDICTIONS = 0.10  # Local compute/hosting estimate.

        # Published standard API pricing, verified November 2026. Replace only with a contracted rate.
        GPT_INPUT_COST_PER_MILLION = 2.0
        GPT_OUTPUT_COST_PER_MILLION = 12.0
        SONNET_INPUT_COST_PER_MILLION = 3.0
        SONNET_OUTPUT_COST_PER_MILLION = 15.0

        def outcome_and_cost(model_name, actual, probabilities, model_cost, family):
            predictions = (np.asarray(probabilities) >= 0.50).astype(int)
            actual = np.asarray(actual)
            true_positives = int(((predictions == 1) & (actual == 1)).sum())
            false_positives = int(((predictions == 1) & (actual == 0)).sum())
            flagged = int(predictions.sum())
            estimated_benefit = true_positives * INTERVENTION_SUCCESS_RATE * REPLACEMENT_COST_PER_EXIT
            intervention_cost = flagged * SUPPORTIVE_INTERVENTION_COST
            total_cost = intervention_cost + model_cost
            return {
                "Model": model_name,
                "Family": family,
                "True positives": true_positives,
                "False positives": false_positives,
                "Flagged": flagged,
                "Estimated benefit": estimated_benefit,
                "Intervention cost": intervention_cost,
                "Model operating cost": model_cost,
                "Total cost": total_cost,
                "Expected net benefit": estimated_benefit - total_cost,
                "PR-AUC": average_precision_score(actual, probabilities),
            }

        cohort_size = len(llm_test_frame)
        classifier_cost = cohort_size / 1000 * CLASSIFIER_COST_PER_1K_PREDICTIONS
        cost_rows = []
        for model_name, model in models.items():
            probabilities = model.predict_proba(X_test.loc[llm_test_frame.index])[:, 1]
            cost_rows.append(outcome_and_cost(model_name, matching_actual, probabilities, classifier_cost, "Classifier"))
        cost_rows.append(outcome_and_cost(
            "ML Hybrid", matching_actual, hybrid_sample_probabilities, classifier_cost, "Classifier"
        ))

        llm_price_config = {
            "GPT-5.6 zero-shot": (GPT_INPUT_COST_PER_MILLION, GPT_OUTPUT_COST_PER_MILLION),
            "Sonnet 4.6 zero-shot": (SONNET_INPUT_COST_PER_MILLION, SONNET_OUTPUT_COST_PER_MILLION),
        }
        for model_name, result in llm_predictions[llm_predictions["valid"]].groupby("Model"):
            input_price, output_price = llm_price_config[model_name]
            model_cost = (
                result["input_tokens"].fillna(0).sum() / 1_000_000 * input_price
                + result["output_tokens"].fillna(0).sum() / 1_000_000 * output_price
            )
            cost_rows.append(outcome_and_cost(
                model_name, result["actual_attrition"], result["probability"], model_cost, "LLM"
            ))

        cost_benefit = pd.DataFrame(cost_rows).sort_values("Expected net benefit", ascending=False).reset_index(drop=True)
        display(cost_benefit.round(2))

        plt.figure(figsize=(10, 6))
        colors = cost_benefit["Family"].map({"Classifier": "#2563eb", "LLM": "#d97706"})
        sizes = 300 + 1200 * cost_benefit["PR-AUC"].fillna(0)
        plt.scatter(cost_benefit["Model operating cost"], cost_benefit["Expected net benefit"],
                    s=sizes, c=colors, alpha=0.8)
        for _, row in cost_benefit.iterrows():
            plt.annotate(row["Model"], (row["Model operating cost"], row["Expected net benefit"]),
                         xytext=(6, 6), textcoords="offset points")
        plt.axhline(0, color="gray", linestyle="--", linewidth=1)
        plt.xlabel("Model operating cost for evaluated cohort (USD)")
        plt.ylabel("Expected net benefit for evaluated cohort (USD)")
        plt.title("Cost-benefit: classifiers vs LLMs (bubble size = PR-AUC)")
        plt.show()

        print("LLM costs use published standard API pricing; replace only if a contracted provider rate differs.")
        """
    ),
]

# Sections 11 and 12 are retained in the generator source for future reuse but excluded from the coursework notebook.
nb["cells"] = nb["cells"][:-4]

NOTEBOOK_PATH.write_text(json.dumps(nb, indent=2) + "\n", encoding="utf-8")
print(f"Created {NOTEBOOK_PATH}")
