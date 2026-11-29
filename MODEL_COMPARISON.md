# Classifier And LLM Comparison

## Study Design

The four classical machine-learning models use the same 70/30 stratified hold-out split, preprocessing, excluded fields, and five-fold stratified validation on the training partition. Models are ranked by Average Precision, then ROC-AUC, then F1 because attrition is the minority class. Accuracy alone is not a selection metric.

Run the study with:

```bash
.venv/bin/python compare_classifiers.py
```

The reproducible output is `artifacts/classifier_comparison.csv` and `artifacts/classifier_comparison.json`.

## Current Held-Out Result

The current run supports the classical-ML recommendation:

| Model | Average Precision | ROC-AUC | F1 | Fit time (seconds) |
|---|---:|---:|---:|---:|
| Logistic Regression | 0.5859 | 0.8118 | 0.4752 | 0.006 |
| RBF SVM | 0.5756 | 0.8024 | 0.5409 | 0.015 |
| Random Forest | 0.4318 | 0.7812 | 0.3077 | 0.260 |
| Decision Tree | 0.2912 | 0.6611 | 0.3600 | 0.008 |

Logistic Regression is the recommended single model because it has the best held-out Average Precision and ROC-AUC, while the RBF SVM remains the strongest F1 alternative.

## Model Roles

| Approach | Role in this study | Benefits | Challenges | Recommendation |
|---|---|---|---|---|
| Logistic Regression | Transparent ML baseline | Fast, explainable, calibrated probabilities | Linear decision boundary | Strong deployment candidate |
| Decision Tree | Explainable rule baseline | Easy to visualize | Can overfit small data | Comparison baseline only |
| Random Forest | Non-linear ensemble | Captures interactions and feature importance | Less transparent; weaker held-out recall in the current study | Useful comparison model |
| RBF SVM | Non-linear ML model | Strong F1 and balanced classification | Harder to explain and calibrate | Useful comparison model |
| Logistic Regression + calibrated SVM hybrid | Probability-ranking candidate | Combines complementary signals | More complex than a single model | Current best probability-ranking experiment |
| GPT-5.6 Terra / Claude Sonnet 4.6 | Aggregate coursework comparison | Compares cost and structured output quality | API cost, privacy, non-determinism, hallucinations | Never use for real employee risk scoring |

## LLM Boundary

`llm_explainer.py` permits only aggregate, human-reviewed findings. It rejects employee identifiers, individual risk scores, probabilities, and predictions. The LLM must not calculate attrition risk or recommend employment actions.

Example:

```python
from llm_explainer import explain_aggregate_findings

summary = {
    "scope": "synthetic aggregate workforce data",
    "high_level_pattern": "Overtime has a strong association with model risk in this sample.",
    "recommended_human_review": "Review aggregate workload and retention-support patterns.",
}
print(explain_aggregate_findings(summary))
```

Set `OPENAI_API_KEY` only when an approved API account and data-handling review are available. No employee-level data should be sent to an external LLM.

## Cost-Benefit View

| Approach | Compute and operating cost | Main benefit | Main risk |
|---|---|---|---|
| Logistic Regression / Decision Tree | Very low | Fast, reproducible, explainable | May miss complex interactions |
| Random Forest / SVM | Low | Better non-linear pattern coverage | More difficult interpretation |
| LLM explanation layer | Per-call API cost or local-compute cost | Clear language for approved aggregate results | Privacy, hallucination, vendor dependency, and inconsistent wording |

For this dataset, classical ML provides the strongest cost-benefit. The LLM adds no predictive value and should be evaluated on explanation quality, policy adherence, cost per explanation, and human review effort rather than ROC-AUC or F1.
