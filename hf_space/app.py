"""Gradio interface for the public employee attrition prediction demonstration."""

from pathlib import Path

import gradio as gr
import joblib
import pandas as pd


ROOT = Path(__file__).parent
MODEL = joblib.load(ROOT / "artifacts" / "attrition_random_forest.joblib")


def predict(age, monthly_income, overtime, job_satisfaction, years_at_company,
            distance_from_home, business_travel, stock_option_level,
            work_life_balance, years_since_promotion):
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
    risk = float(MODEL.predict_proba(pd.DataFrame([row]))[0, 1])
    if risk >= 0.75:
        band = "Critical"
    elif risk >= 0.50:
        band = "High"
    elif risk >= 0.25:
        band = "Medium"
    else:
        band = "Low"
    return f"## {band} risk signal: {risk:.1%}\n\nAcademic demonstration only. Do not use this output for automated or adverse employment decisions."


with gr.Blocks(title="Employee Attrition Risk Explorer") as demo:
    gr.Markdown("# Employee Attrition Risk Explorer\nAcademic Random Forest demonstration. Do not enter real employee data without approved privacy and governance controls.")
    with gr.Row():
        with gr.Column():
            age = gr.Slider(18, 70, value=32, step=1, label="Age")
            monthly_income = gr.Number(value=5000, label="Monthly income")
            overtime = gr.Dropdown(["No", "Yes"], value="No", label="Works overtime")
            job_satisfaction = gr.Slider(1, 4, value=3, step=1, label="Job satisfaction")
            years_at_company = gr.Slider(0, 50, value=5, step=1, label="Years at company")
        with gr.Column():
            distance_from_home = gr.Slider(0, 100, value=8, step=1, label="Distance from home")
            business_travel = gr.Dropdown(["Non-Travel", "Travel_Rarely", "Travel_Frequently"], value="Travel_Rarely", label="Business travel")
            stock_option_level = gr.Slider(0, 3, value=1, step=1, label="Stock option level")
            work_life_balance = gr.Slider(1, 4, value=3, step=1, label="Work-life balance")
            years_since_promotion = gr.Slider(0, 50, value=2, step=1, label="Years since last promotion")
    submit = gr.Button("Estimate attrition risk", variant="primary")
    output = gr.Markdown()
    submit.click(
        predict,
        [age, monthly_income, overtime, job_satisfaction, years_at_company, distance_from_home, business_travel, stock_option_level, work_life_balance, years_since_promotion],
        output,
    )


if __name__ == "__main__":
    demo.launch()
