---
title: Employee Attrition Risk Explorer
emoji: HR
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: 5.0.0
app_file: app.py
pinned: false
license: mit
---

# Employee Attrition Risk Explorer

An academic Streamlit demonstration using a class-balanced Random Forest classifier to estimate employee attrition risk.

## Responsible Use

This demonstration must not be used to make automated, adverse, or high-impact employment decisions. It is intended only to support research and voluntary retention conversations. The model was trained on IBM's synthetic sample HR Attrition dataset and is not suitable for real-world deployment without privacy, fairness, legal, security, and human-oversight controls.

## Technical Summary

- Model: class-balanced Random Forest classifier
- Preprocessing: median imputation for numeric features and one-hot encoding for categorical features
- Evaluation: ROC-AUC and average precision on a held-out test split
- Protected attribute handling: Gender is excluded from model inputs
