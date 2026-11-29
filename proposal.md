# Explainable Employee Attrition Prediction

## Business Case
Employee turnover creates direct recruitment costs, lost institutional knowledge, and delivery disruption. This project demonstrates how HR teams can use historical workforce data to identify attrition-risk patterns early and focus voluntary retention conversations on the right employee groups.

## Objective
Build an explainable Random Forest classification model that estimates whether an employee is likely to leave, then expose the result in a simple decision-support application. The model is not an automated decision-maker and must never be used to deny opportunities, compensation, promotion, or employment.

## Proposed Solution
The solution uses the IBM sample HR Attrition dataset (1,470 records) and predicts the binary target `Attrition` (`Yes` / `No`). It prepares numeric and categorical attributes, trains a class-balanced Random Forest classifier, and evaluates ROC-AUC and average precision on a held-out test set. The app displays an estimated risk probability and global feature importance.

## Users And Decisions Supported
- HR business partners: prioritize voluntary check-ins and retention-program outreach.
- People leaders: understand aggregated risk patterns, not rank individuals for adverse action.
- HR analytics: monitor model quality, drift, fairness, and intervention outcomes.

## Success Measures
- Technical: ROC-AUC and average precision on a held-out test set.
- Operational: percentage of high-risk signals reviewed by an HR partner.
- Business: voluntary attrition reduction in groups receiving appropriate retention support.

## Risks And Controls
The sample data is synthetic and unsuitable for operational deployment. A production implementation requires legal review, employee-notice and privacy controls, access restriction, protected-attribute fairness analysis, regular bias monitoring, human review, and proof that interventions help employees rather than penalize them.
