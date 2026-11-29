# Business Problem: Voluntary Attrition in an IT Company

## Context

An IT company depends on skilled engineers, product specialists, support staff, and managers whose domain knowledge is built over time. Voluntary attrition can delay roadmap delivery, increase the burden on remaining teams, disrupt customer support, and create substantial replacement and onboarding cost. The impact is especially acute when employees with scarce technical skills or deep product context leave before knowledge can be transferred.

The company typically sees attrition only after an employee resigns. At that point, managers have limited time to understand the pattern, prepare a transition plan, or offer voluntary support. HR and engineering leadership need a more consistent way to monitor aggregate retention pressure and identify themes worth investigating.

## Problem Statement

The business problem is to build an academic decision-support prototype that estimates the probability of voluntary attrition from historical, synthetic workforce attributes. The prototype should help an IT company's HR and leadership teams answer these aggregate questions:

- Where is retention pressure concentrated across workforce categories such as job role, department, overtime, and travel pattern?
- Which work-related attributes are most strongly associated with elevated predicted attrition risk in the sample?
- Which data attributes add little predictive value and could be removed to simplify data collection and model maintenance?
- Which classifier or hybrid approach gives the strongest validated predictive performance on the available data?

## Intended Users And Decisions

| Intended user | Supported activity | Not supported |
|---|---|---|
| HR and people analytics | Review aggregate retention patterns; plan voluntary support programs; validate workforce-data quality. | Individual employment decisions. |
| Engineering and delivery leadership | Assess aggregate capacity and knowledge-transfer risk; plan staffing contingencies. | Hiring, firing, promotion, compensation, or performance decisions about a named employee. |
| Workforce-planning teams | Model potential retention pressure in scenarios and monitor trends over time. | Automated ranking or adverse treatment of employees. |

## Analytical Objective

Develop and compare four classical binary classifiers that predict `Attrition = Yes/No` from the synthetic IBM HR dataset. Select a final model or hybrid only when it improves predeclared validation metrics on an untouched test set.

The study will evaluate:

- Logistic Regression for a transparent probability baseline.
- Decision Tree for interpretable rules.
- Random Forest for non-linear interactions and tree-based feature importance.
- RBF Support Vector Machine for non-linear classification boundaries.
- A Logistic Regression + calibrated SVM hybrid candidate, evaluated using out-of-fold training predictions before final hold-out testing.
- An optional LLM explanation layer for human-reviewed aggregate findings only; it is not a prediction model.

## Success Measures

Because attrition is the minority class, overall accuracy is necessary but insufficient. The study will report:

- Accuracy and balanced accuracy.
- ROC-AUC and Average Precision for probability ranking.
- Precision, recall, and F1-score for the attrition class.
- Confusion matrices to show false-positive and false-negative trade-offs.
- Training time, explainability, and attribute-minimization results.

The final selected model must be chosen using a documented metric priority and not by visually selecting the most favorable test result.

## Expected Outputs

- A detailed data dictionary and responsible-use assessment for every attribute.
- Four-classifier comparison code, metrics, and model-selection rationale.
- Hybrid-model experiment code and validation evidence.
- Classifier and LLM comparison and cost-benefit analysis.
- An LLM explanation utility with person-level data and risk-score blocking controls.
- Attribute-importance analysis and a comparison of full versus reduced feature sets.
- A UI that displays model metrics, an individual synthetic-profile probability, aggregate workforce risk bands, and high/low attribute patterns.

## Assumptions And Constraints

- The IBM dataset is synthetic and supports academic demonstration only.
- Predictions are correlations in the sample, not evidence of an employee's intent or the cause of attrition.
- Aggregate trends may inform voluntary retention planning, but no output may be used for hiring, firing, promotion, compensation, discipline, or automated adverse action.
- Any real implementation would require approved data sources, privacy notice, legal review, fairness testing, human oversight, access controls, and monitoring for drift and bias.
