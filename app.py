"""Streamlit interface for the hybrid attrition-risk course demonstration."""

import json
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st


ROOT = Path(__file__).parent
HYBRID_PATH = ROOT / "artifacts" / "attrition_logistic_svm_hybrid.joblib"
HYBRID_STUDY_PATH = ROOT / "artifacts" / "hybrid_model_study.json"
IMPORTANCE_PATH = ROOT / "artifacts" / "raw_attribute_permutation_importance.csv"
REDUCTION_PATH = ROOT / "artifacts" / "reduced_attribute_comparison.json"


@st.cache_resource
def load_assets():
    return (
        joblib.load(HYBRID_PATH),
        json.loads(HYBRID_STUDY_PATH.read_text()),
        pd.read_csv(IMPORTANCE_PATH),
        json.loads(REDUCTION_PATH.read_text()),
    )


def risk_band(risk):
    if risk >= 0.75:
        return "Critical"
    if risk >= 0.50:
        return "High"
    if risk >= 0.25:
        return "Medium"
    return "Low"


st.set_page_config(page_title="Attrition Risk Explorer", page_icon="HR", layout="wide")
st.title("Employee Attrition Risk Explorer")
st.caption("Logistic Regression + calibrated SVM hybrid | Academic demonstration only. Do not use predictions as an automated employment decision.")

if not HYBRID_PATH.exists():
    st.error("Hybrid artifacts are missing. Run `python train_hybrid_model.py` first.")
    st.stop()

hybrid, study, importance, reduction = load_assets()
left, right = st.columns([1, 1])
with left:
    age = st.slider("Age", 18, 60, 32)
    monthly_income = st.number_input("Monthly income", min_value=1000, max_value=30000, value=5000, step=250)
    overtime = st.selectbox("Works overtime", ["No", "Yes"])
    job_satisfaction = st.slider("Job satisfaction (1 low - 4 high)", 1, 4, 3)
    years_at_company = st.slider("Years at company", 0, 40, 5)
with right:
    distance_from_home = st.slider("Distance from home", 1, 30, 8)
    business_travel = st.selectbox("Business travel", ["Non-Travel", "Travel_Rarely", "Travel_Frequently"])
    stock_option_level = st.slider("Stock option level", 0, 3, 1)
    work_life_balance = st.slider("Work-life balance (1 low - 4 high)", 1, 4, 3)
    years_since_promotion = st.slider("Years since last promotion", 0, 15, 2)

if st.button("Estimate attrition risk", type="primary"):
    row = {
        "Age": age,
        "BusinessTravel": business_travel,
        "DailyRate": 800,
        "Department": "Research & Development",
        "DistanceFromHome": distance_from_home,
        "Education": 3,
        "EducationField": "Life Sciences",
        "EnvironmentSatisfaction": 3,
        "HourlyRate": 65,
        "JobInvolvement": 3,
        "JobLevel": 2,
        "JobRole": "Research Scientist",
        "JobSatisfaction": job_satisfaction,
        "MaritalStatus": "Married",
        "MonthlyIncome": monthly_income,
        "MonthlyRate": 14000,
        "NumCompaniesWorked": 2,
        "OverTime": overtime,
        "PercentSalaryHike": 14,
        "PerformanceRating": 3,
        "RelationshipSatisfaction": 3,
        "StockOptionLevel": stock_option_level,
        "TotalWorkingYears": max(years_at_company, 6),
        "TrainingTimesLastYear": 3,
        "WorkLifeBalance": work_life_balance,
        "YearsAtCompany": years_at_company,
        "YearsInCurrentRole": min(years_at_company, 3),
        "YearsSinceLastPromotion": years_since_promotion,
        "YearsWithCurrManager": min(years_at_company, 3),
    }
    profile = pd.DataFrame([row])
    logistic_risk = hybrid["logistic_model"].predict_proba(profile)[0, 1]
    svm_risk = hybrid["svm_model"].predict_proba(profile)[0, 1]
    risk = hybrid["logistic_weight"] * logistic_risk + hybrid["svm_weight"] * svm_risk
    band = risk_band(risk)
    st.metric("Estimated attrition risk", f"{risk:.1%}", band)
    if band == "Critical":
        st.error("Critical-risk signal. Use this only to prompt a voluntary retention conversation, never as an automated decision.")
    elif band in {"High", "Medium"}:
        st.warning(f"{band}-risk signal. Use this only to prompt a voluntary retention conversation, never as an automated decision.")
    else:
        st.success("Low-risk signal relative to the training sample.")

st.divider()
metrics_column, importance_column = st.columns([1, 2])
with metrics_column:
    st.subheader("Hybrid validation")
    metrics = study["held_out_test_results"]["hybrid"]
    st.metric("Accuracy", f"{metrics['accuracy']:.1%}")
    st.metric("ROC-AUC", f"{metrics['roc_auc']:.4f}")
    st.metric("Average precision", f"{metrics['average_precision']:.4f}")
    st.metric("Attrition recall", f"{metrics['recall']:.1%}")
    weights = study["selected_weights"]
    st.caption(f"Hybrid weights: {weights['logistic_regression']:.0%} Logistic Regression / {weights['calibrated_svm']:.0%} calibrated SVM")
with importance_column:
    st.subheader("Attribute impact on prediction quality")
    st.caption("Permutation importance: Average Precision decreases when an important attribute is shuffled.")
    st.bar_chart(importance.head(10).set_index("attribute")["average_precision_decrease"])

st.divider()
high_attributes, low_attributes = st.columns(2)
with high_attributes:
    st.subheader("Higher-impact attributes")
    st.dataframe(
        importance.head(8).rename(columns={"attribute": "Attribute", "average_precision_decrease": "AP decrease", "importance_std": "Variation"}),
        hide_index=True,
        use_container_width=True,
    )
with low_attributes:
    st.subheader("Lower-impact attributes")
    st.dataframe(
        importance.tail(8).sort_values("average_precision_decrease").rename(columns={"attribute": "Attribute", "average_precision_decrease": "AP decrease", "importance_std": "Variation"}),
        hide_index=True,
        use_container_width=True,
    )

st.subheader("Removing lower-impact attributes")
st.caption("Weak attributes were chosen from a training-only validation split. The table compares each variant once on the held-out test set.")
st.dataframe(pd.DataFrame(reduction["results"]), hide_index=True, use_container_width=True)

st.info("Limitations: the sample is historical and synthetic. Validate performance, fairness, privacy, and business impact before any real-world use.")
