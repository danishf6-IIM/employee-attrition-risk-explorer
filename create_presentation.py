"""Create the technical project presentation as a PowerPoint deck."""

import json
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt


ROOT = Path(__file__).parent
OUTPUT = ROOT / "Employee_Attrition_Prediction.pptx"
METRICS_PATH = ROOT / "artifacts" / "metrics.json"
COMPARISON_PATH = ROOT / "artifacts" / "classifier_comparison.json"
HYBRID_PATH = ROOT / "artifacts" / "hybrid_model_study.json"
REDUCTION_PATH = ROOT / "artifacts" / "reduced_attribute_comparison.json"


def add_slide(presentation, title, bullets):
    slide = presentation.slides.add_slide(presentation.slide_layouts[5])
    title_box = slide.shapes.add_textbox(Inches(0.7), Inches(0.45), Inches(12), Inches(0.6))
    title_frame = title_box.text_frame
    title_frame.text = title
    title_frame.paragraphs[0].font.size = Pt(30)
    title_frame.paragraphs[0].font.bold = True

    body_box = slide.shapes.add_textbox(Inches(0.9), Inches(1.4), Inches(11.5), Inches(5.5))
    body = body_box.text_frame
    body.clear()
    for index, bullet in enumerate(bullets):
        paragraph = body.paragraphs[0] if index == 0 else body.add_paragraph()
        paragraph.text = bullet
        paragraph.level = 0
        paragraph.font.size = Pt(20)
        paragraph.space_after = Pt(14)


def main():
    metrics = json.loads(METRICS_PATH.read_text())
    comparison = json.loads(COMPARISON_PATH.read_text())
    hybrid = json.loads(HYBRID_PATH.read_text())
    reduction = json.loads(REDUCTION_PATH.read_text())
    results = {item["model"]: item for item in comparison["results"]}
    hybrid_results = hybrid["held_out_test_results"]
    reduced_results = {item["model_variant"]: item for item in reduction["results"]}
    presentation = Presentation()
    presentation.slide_width = Inches(13.333)
    presentation.slide_height = Inches(7.5)
    add_slide(presentation, "Employee Attrition Prediction for an IT Company", [
        "AI and Data Science course project",
        "Workforce-planning and voluntary retention decision-support prototype",
        "Prepared by: <your name>",
    ])
    add_slide(presentation, "Business Problem", [
        "Voluntary attrition can delay roadmaps, increase on-call and support burden, disrupt customer continuity, and create knowledge-transfer gaps.",
        "The problem: leadership often sees attrition only after resignation and lacks an early aggregate view of retention pressure.",
        "Goal: identify aggregate patterns that can support voluntary retention and capacity-planning conversations.",
    ])
    add_slide(presentation, "Dataset", [
        "IBM sample HR Attrition dataset: 1,470 employee records.",
        "Target: Attrition (Yes / No).",
        "Features: overtime, income, satisfaction, tenure, travel, role, distance, and promotion history.",
        "Data dictionary documents every attribute, its business meaning, and its appropriate model treatment.",
        "Important limitation: sample data is synthetic and not production-ready.",
    ])
    add_slide(presentation, "Machine Learning Framing", [
        "Supervised binary classification problem.",
        "Positive class: employee attrition = Yes.",
        f"Train/test split: {metrics['train_test_split']} with {metrics['train_rows']} training and {metrics['test_rows']} test records.",
        "Metrics: accuracy, balanced accuracy, ROC-AUC, average precision, precision, recall, F1, and confusion matrix.",
    ])
    add_slide(presentation, "Data Preparation", [
        "Remove target, employee identifier, and constant columns.",
        "Median imputation for numeric data; most-frequent imputation for categorical data.",
        "One-hot encode categorical features in a scikit-learn pipeline.",
        "Keep preprocessing and model together to avoid train-serving mismatch.",
    ])
    add_slide(presentation, "Four-Classifier Study", [
        "The same stratified split, preprocessing, and minority-class evaluation are used for every classifier.",
        f"Logistic Regression: Average Precision {results['Logistic Regression']['test_average_precision']:.4f}; ROC-AUC {results['Logistic Regression']['test_roc_auc']:.4f}.",
        f"RBF SVM: F1 {results['SVM (RBF)']['test_f1']:.4f}; balanced accuracy {results['SVM (RBF)']['test_balanced_accuracy']:.4f}.",
        f"Random Forest: Average Precision {results['Random Forest']['test_average_precision']:.4f}; ROC-AUC {results['Random Forest']['test_roc_auc']:.4f}.",
        "Model selection considers probability ranking, recall, F1, explainability, and practical use; accuracy is not used alone.",
    ])
    add_slide(presentation, "Classifier And LLM Comparison", [
        "Logistic Regression, Decision Tree, Random Forest, and RBF SVM are compared using the same leakage-safe evaluation design.",
        "Logistic Regression is the recommended single classifier because it leads the held-out probability-ranking metrics.",
        "The browser dashboard lets users select a classifier and updates both the aggregate synthetic-workforce results and profile prediction.",
        "Logistic Regression remains the strongest single-model choice when probability ranking, recall, explainability, and low operating cost are considered together.",
        "GPT-5.6 Terra and Claude Sonnet 4.6 are compared only for controlled coursework cost and output-quality evaluation.",
    ])
    add_slide(presentation, "Hybrid Model Study", [
        "A hybrid combines complementary probability signals and selects its weights from training-only out-of-fold predictions.",
        f"Held-out hybrid: accuracy {hybrid_results['hybrid']['accuracy']:.1%}; ROC-AUC {hybrid_results['hybrid']['roc_auc']:.4f}; Average Precision {hybrid_results['hybrid']['average_precision']:.4f}.",
        f"The hybrid has the strongest probability-ranking metrics in the study; SVM alone has the highest raw accuracy ({hybrid_results['calibrated_svm']['accuracy']:.1%}) but lower recall ({hybrid_results['calibrated_svm']['recall']:.1%}).",
        "This trade-off is reported explicitly rather than claiming a single model wins every measure.",
    ])
    add_slide(presentation, "Attribute Analysis And Simplification", [
        "Permutation importance measures how much prediction quality falls when a raw attribute is shuffled.",
        "High-impact patterns include overtime, job role, total working years, time since promotion, job satisfaction, and monthly income.",
        "Lower-impact attributes are tested for removal through a training-only selection process before final testing.",
        f"Removing six lower-impact attributes improved Average Precision from {reduced_results['All attributes']['average_precision']:.4f} to {reduced_results['Drop weakest 6']['average_precision']:.4f} and recall from {reduced_results['All attributes']['recall']:.1%} to {reduced_results['Drop weakest 6']['recall']:.1%}.",
    ])
    add_slide(presentation, "Working Application", [
        "Streamlit app accepts a synthetic workforce profile and returns a probability with Low, Medium, High, or Critical risk bands.",
        "Shows held-out model metrics, aggregate workforce risk patterns, and higher- and lower-impact attributes.",
        "Displays the full-versus-reduced-attribute comparison so simplification is transparent.",
        "Includes an explicit academic-use and responsible-use restriction.",
        "Run locally: streamlit run app.py",
    ])
    add_slide(presentation, "Responsible AI And Next Steps", [
        "Do not use predictions for hiring, firing, promotion, pay, discipline, or any automated employment decision.",
        "Treat predictions as aggregate planning indicators, not evidence of intent, performance, or cause of attrition.",
        "Any real implementation requires approved data, privacy and legal review, fairness testing, human oversight, and monitoring.",
        "Next: validate the approach on approved, representative data and assess whether voluntary interventions improve outcomes.",
    ])
    add_slide(presentation, "Cost-Benefit And Deployment Decision", [
        "Classical ML: very low compute cost, fast training, reproducible evaluation, and clearer explanations. Best fit for this coursework dataset.",
        "LLM: per-call API or local-compute cost, privacy review, and hallucination risk. Use only for aggregate explanations, never scoring or employment decisions.",
        "Recommendation: retain Logistic Regression or the validated hybrid for scoring; use an LLM only as an optional, constrained explanation assistant.",
    ])
    presentation.save(OUTPUT)
    print(f"Created {OUTPUT}")


if __name__ == "__main__":
    main()
