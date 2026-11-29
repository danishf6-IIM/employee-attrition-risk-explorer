"""Cloud Run service for the employee attrition Random Forest demonstration."""

import os
import secrets
from pathlib import Path
from typing import Optional

import joblib
import pandas as pd
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field


MODEL_PATH = Path(__file__).parent.parent / "artifacts" / "attrition_random_forest.joblib"
MODEL = joblib.load(MODEL_PATH)
API_KEY = os.environ.get("API_KEY")
app = FastAPI(title="Employee Attrition Prediction API", version="1.0.0")


class EmployeeProfile(BaseModel):
    age: int = Field(ge=18, le=70)
    monthly_income: int = Field(ge=0, le=100000)
    overtime: str
    job_satisfaction: int = Field(ge=1, le=4)
    years_at_company: int = Field(ge=0, le=50)
    distance_from_home: int = Field(ge=0, le=100)
    business_travel: str
    stock_option_level: int = Field(ge=0, le=3)
    work_life_balance: int = Field(ge=1, le=4)
    years_since_promotion: int = Field(ge=0, le=50)


def require_api_key(authorization):
    if not API_KEY:
        return
    expected = f"Bearer {API_KEY}"
    if not authorization or not secrets.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Unauthorized")


def to_model_row(profile):
    return {
        "Age": profile.age,
        "BusinessTravel": profile.business_travel,
        "DailyRate": 800,
        "Department": "Research & Development",
        "DistanceFromHome": profile.distance_from_home,
        "Education": 3,
        "EducationField": "Life Sciences",
        "EnvironmentSatisfaction": 3,
        "HourlyRate": 65,
        "JobInvolvement": 3,
        "JobLevel": 2,
        "JobRole": "Research Scientist",
        "JobSatisfaction": profile.job_satisfaction,
        "MaritalStatus": "Married",
        "MonthlyIncome": profile.monthly_income,
        "MonthlyRate": 14000,
        "NumCompaniesWorked": 2,
        "OverTime": profile.overtime,
        "PercentSalaryHike": 14,
        "PerformanceRating": 3,
        "RelationshipSatisfaction": 3,
        "StockOptionLevel": profile.stock_option_level,
        "TotalWorkingYears": max(profile.years_at_company, 6),
        "TrainingTimesLastYear": 3,
        "WorkLifeBalance": profile.work_life_balance,
        "YearsAtCompany": profile.years_at_company,
        "YearsInCurrentRole": min(profile.years_at_company, 3),
        "YearsSinceLastPromotion": profile.years_since_promotion,
        "YearsWithCurrManager": min(profile.years_at_company, 3),
    }


def risk_band(risk):
    if risk >= 0.75:
        return "critical"
    if risk >= 0.50:
        return "high"
    if risk >= 0.25:
        return "medium"
    return "low"


@app.get("/health")
def health():
    return {"status": "ok", "model": "random-forest"}


@app.post("/predict")
def predict(profile: EmployeeProfile, authorization: Optional[str] = Header(default=None)):
    require_api_key(authorization)
    risk = float(MODEL.predict_proba(pd.DataFrame([to_model_row(profile)]))[0, 1])
    return {
        "attrition_risk": round(risk, 4),
        "risk_band": risk_band(risk),
        "notice": "Academic demonstration only. Never use this output for automated or adverse employment decisions.",
    }
