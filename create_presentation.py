"""Build the seminar presentation for the employee attrition study."""

import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt


ROOT = Path(__file__).parent
OUTPUT = ROOT / "Employee_Attrition_Seminar_Deck.pptx"
COMPARISON_PATH = ROOT / "artifacts" / "classifier_comparison.json"
HYBRID_PATH = ROOT / "artifacts" / "hybrid_model_study.json"
GPT_COST_PATH = ROOT / "artifacts" / "gpt_zero_shot_cost_estimate.json"
SONNET_COST_PATH = ROOT / "artifacts" / "sonnet_zero_shot_cost_estimate.json"

COLAB_URL = "https://colab.research.google.com/drive/1qZyk5CjfNnirMz5kqhQuYCVhRxcq6_wV"
GITHUB_URL = "https://github.com/danishf6-IIM/employee-attrition-risk-explorer"
APP_URL = "https://script.google.com/macros/s/AKfycbw3rtm8WetMlV9-X5QLVX4O7KtBO7X0bOJrchliaRGEV96xiKCbfvk7aryjvtFl7raY/exec"
DATASET_URL = "https://github.com/IBM/employee-attrition-aif360"

NAVY = RGBColor(13, 22, 39)
NAVY_2 = RGBColor(22, 37, 62)
INK = RGBColor(25, 39, 64)
WHITE = RGBColor(250, 252, 255)
MUTED = RGBColor(164, 179, 202)
LINE = RGBColor(59, 80, 114)
PURPLE = RGBColor(139, 92, 246)
TEAL = RGBColor(45, 212, 191)
AMBER = RGBColor(251, 191, 36)
CORAL = RGBColor(251, 113, 133)
PALE = RGBColor(235, 240, 249)
SLIDE_W = 13.333
SLIDE_H = 7.5


def color(hex_value):
    return RGBColor.from_string(hex_value)


def add_rect(slide, x, y, w, h, fill, radius=False, line=None):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
        Inches(x), Inches(y), Inches(w), Inches(h),
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = line or fill
    return shape


def add_ellipse(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.fill.background()
    return shape


def add_text(slide, text, x, y, w, h, size=18, color_value=WHITE, bold=False,
             align=PP_ALIGN.LEFT, font="Aptos", valign=MSO_ANCHOR.TOP, link=None):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = 0
    frame.margin_right = 0
    frame.margin_top = 0
    frame.margin_bottom = 0
    frame.vertical_anchor = valign
    paragraph = frame.paragraphs[0]
    paragraph.text = text
    paragraph.alignment = align
    paragraph.font.name = font
    paragraph.font.size = Pt(size)
    paragraph.font.bold = bold
    paragraph.font.color.rgb = color_value
    if link:
        paragraph.runs[0].hyperlink.address = link
    return box


def add_bullets(slide, items, x, y, w, h, size=17, accent=TEAL):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = 0
    frame.margin_right = 0
    for index, item in enumerate(items):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.text = item
        paragraph.font.name = "Aptos"
        paragraph.font.size = Pt(size)
        paragraph.font.color.rgb = WHITE
        paragraph.space_after = Pt(12)
        paragraph.level = 0
        paragraph.text = "• " + item
    return box


def base_slide(prs, section, number):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    background = slide.background.fill
    background.solid()
    background.fore_color.rgb = NAVY
    # These restrained arcs carry the visual system used by the approved slides.
    add_ellipse(slide, 9.55, -2.35, 5.25, 5.25, color("0E1D31"))
    add_ellipse(slide, 10.45, -1.65, 4.45, 4.45, color("10243A"))
    add_ellipse(slide, -2.45, 5.25, 6.35, 4.15, color("10243A"))
    add_rect(slide, 0, 0, 0.18, SLIDE_H, PURPLE)
    add_text(slide, section.upper(), 0.62, 0.35, 4.5, 0.25, 9, TEAL, True)
    add_text(slide, f"{number:02d}", 12.25, 0.32, 0.45, 0.24, 9, MUTED, True, PP_ALIGN.RIGHT)
    add_rect(slide, 0.62, 7.12, 12.1, 0.01, LINE)
    add_text(slide, "Employee Attrition Prediction", 0.62, 7.2, 4.5, 0.18, 8, MUTED)
    return slide


def slide_title(slide, title, subtitle=None):
    add_text(slide, title, 0.62, 0.68, 11.7, 0.62, 29, WHITE, True)
    if subtitle:
        add_text(slide, subtitle, 0.64, 1.34, 11.4, 0.42, 12, MUTED)


def metric_card(slide, x, y, w, label, value, note="", accent=TEAL,
                height=1.35, value_size=23, note_size=8, note_height=0.18):
    add_rect(slide, x, y, w, height, NAVY_2, True, LINE)
    add_rect(slide, x, y, 0.06, height, accent, True)
    add_text(slide, label.upper(), x + 0.23, y + 0.18, w - 0.36, 0.2, 9, MUTED, True)
    add_text(slide, value, x + 0.23, y + 0.42, w - 0.3, 0.4, value_size, WHITE, True)
    if note:
        add_text(slide, note, x + 0.23, y + 0.96, w - 0.32, note_height, note_size, MUTED)


def table(slide, columns, rows, x, y, widths, row_height=0.45, highlight_row=None):
    cursor = x
    for label, width in zip(columns, widths):
        add_rect(slide, cursor, y, width, row_height, PURPLE, False, PURPLE)
        add_text(slide, label, cursor + 0.08, y + 0.11, width - 0.16, 0.18, 9, WHITE, True)
        cursor += width
    for row_index, row in enumerate(rows):
        cursor = x
        fill = NAVY_2 if row_index % 2 == 0 else color("172A46")
        if row_index == highlight_row:
            fill = color("213B59")
        for value, width in zip(row, widths):
            add_rect(slide, cursor, y + row_height * (row_index + 1), width, row_height, fill, False, LINE)
            value = str(value)
            add_text(slide, value, cursor + 0.08, y + row_height * (row_index + 1) + 0.11,
                     width - 0.16, 0.18, 9, TEAL if value.startswith("http") else WHITE,
                     row_index == highlight_row, link=value if value.startswith("http") else None)
            cursor += width


def bar(slide, label, value, maximum, x, y, width, accent, note):
    add_text(slide, label, x, y, 1.8, 0.2, 11, WHITE, True)
    add_rect(slide, x + 1.85, y + 0.04, width, 0.14, color("2A3D5B"), True)
    add_rect(slide, x + 1.85, y + 0.04, width * value / maximum, 0.14, accent, True)
    add_text(slide, note, x + 1.85 + width + 0.15, y - 0.02, 1.25, 0.24, 10, WHITE, True)


def model_slide(prs, number, name, idea, strengths, tradeoffs, metrics, accent):
    slide = base_slide(prs, "Experiments", number)
    slide_title(slide, name, idea)
    model_metrics = [
        ("Accuracy", f"{metrics['accuracy']:.1%}", "Correct labels at the 50% cutoff"),
        ("Precision", f"{metrics['precision']:.1%}", "How reliable a risk flag is"),
        ("Recall", f"{metrics['recall']:.1%}", "Actual attrition cases found"),
        ("F1", f"{metrics['f1']:.4f}", "Balance of precision and recall"),
        ("ROC-AUC", f"{metrics['roc']:.4f}", "Risk-ranking quality across thresholds"),
    ]
    for index, (label, value, note) in enumerate(model_metrics):
        metric_card(
            slide, 0.75 + index * 2.32, 1.95, 2.18, label, value, note, accent,
            height=1.45, value_size=20, note_size=7, note_height=0.34,
        )
    add_rect(slide, 0.75, 3.65, 5.55, 2.45, NAVY_2, True, LINE)
    add_text(slide, "Where the metrics help", 1.02, 3.92, 4.7, 0.3, 16, accent, True)
    add_bullets(slide, strengths, 1.02, 4.35, 4.75, 1.55, 11, accent)
    add_rect(slide, 6.62, 3.65, 5.35, 2.45, NAVY_2, True, LINE)
    add_text(slide, "Metric trade-offs", 6.9, 3.92, 4.5, 0.3, 16, AMBER, True)
    add_bullets(slide, tradeoffs, 6.9, 4.35, 4.35, 1.55, 11, AMBER)
    return slide


def main():
    comparison = json.loads(COMPARISON_PATH.read_text())
    hybrid = json.loads(HYBRID_PATH.read_text())
    gpt_cost = json.loads(GPT_COST_PATH.read_text())
    sonnet_cost = json.loads(SONNET_COST_PATH.read_text())
    standalone = {item["model"]: item for item in comparison["results"]}
    hybrid_metrics = hybrid["held_out_test_results"]["hybrid"]
    hybrid_weights = hybrid["selected_weights"]

    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)

    # 01 Title
    slide = base_slide(prs, "Employee Attrition Prediction", 1)
    add_rect(slide, 0.65, 1.05, 11.9, 5.35, NAVY_2, True, NAVY_2)
    add_text(slide, "From Attrition Data\nto Better Retention Conversations", 1.08, 1.65, 8.3, 1.35, 34, WHITE, True)
    add_text(slide, "An explainable machine-learning study for workforce planning", 1.1, 3.25, 7.6, 0.35, 16, MUTED)
    add_rect(slide, 1.1, 4.05, 1.45, 0.34, TEAL, True)
    add_text(slide, "ATTRITION STUDY", 1.2, 4.14, 1.25, 0.15, 8, NAVY, True, PP_ALIGN.CENTER)
    add_text(slide, "IBM synthetic HR data | 5 classifiers | browser-local application", 1.1, 4.72, 7.8, 0.25, 12, WHITE)
    add_text(slide, "Danish Farid", 1.1, 5.58, 3.5, 0.28, 14, TEAL, True)
    add_text(slide, "Machine Learning Project", 1.1, 5.9, 4.5, 0.22, 11, MUTED)
    for index, (label, accent) in enumerate((("DATA", TEAL), ("MODELS", PURPLE), ("DECISION", AMBER))):
        x = 9.35 + index * 0.98
        add_rect(slide, x, 2.15, 0.73, 0.73, accent, True)
        add_text(slide, label, x - 0.1, 3.02, 0.95, 0.2, 7, MUTED, True, PP_ALIGN.CENTER)

    # 02 Problem definition
    slide = base_slide(prs, "Problem Definition", 2)
    slide_title(slide, "Attrition is seen too late", "The decision gap is not prediction alone; it is earlier, aggregate visibility.")
    add_rect(slide, 0.75, 2.0, 3.55, 3.8, NAVY_2, True, LINE)
    add_text(slide, "Today", 1.02, 2.32, 2.4, 0.3, 18, CORAL, True)
    add_text(slide, "Resignation\nsubmitted", 1.02, 2.93, 2.3, 0.8, 28, WHITE, True)
    add_text(slide, "Limited time to understand patterns, transfer knowledge, or plan capacity.", 1.02, 4.27, 2.7, 0.9, 14, MUTED)
    add_rect(slide, 4.68, 2.0, 3.55, 3.8, NAVY_2, True, LINE)
    add_text(slide, "Question", 4.95, 2.32, 2.4, 0.3, 18, AMBER, True)
    add_text(slide, "Where is\nretention pressure?", 4.95, 2.93, 2.7, 0.8, 25, WHITE, True)
    add_text(slide, "Find workforce-level themes worth investigating before a resignation occurs.", 4.95, 4.27, 2.75, 0.9, 14, MUTED)
    add_rect(slide, 8.61, 2.0, 3.55, 3.8, NAVY_2, True, LINE)
    add_text(slide, "Scope", 8.88, 2.32, 2.4, 0.3, 18, TEAL, True)
    add_text(slide, "Decision support,\nnot decision making", 8.88, 2.93, 2.85, 0.8, 23, WHITE, True)
    add_text(slide, "Aggregate planning and voluntary support. Never automated employment actions.", 8.88, 4.27, 2.8, 0.9, 14, MUTED)

    # 03 Motivation
    slide = base_slide(prs, "Motivation", 3)
    slide_title(slide, "Why this matters in an IT company")
    table(slide, ["Business effect", "Why attrition matters", "What this study provides"], [
        ["Delivery", "Knowledge gaps can delay roadmaps and handovers.", "Early aggregate capacity signal"],
        ["Customer support", "Specialist exits can disrupt continuity.", "Patterns by role, travel and overtime"],
        ["People planning", "Reactive action limits voluntary support options.", "Evidence for human-led conversations"],
    ], 0.75, 1.95, [2.1, 5.2, 4.0], 0.78)
    metric_card(slide, 0.75, 5.15, 3.45, "Objective", "Prioritize", "Retention pressure for review", TEAL)
    metric_card(slide, 4.54, 5.15, 3.45, "Guardrail", "Do not infer", "Intent, performance or cause", CORAL)
    metric_card(slide, 8.33, 5.15, 3.45, "Decision", "Human-led", "Voluntary support and planning", PURPLE)

    # 04 Approach
    slide = base_slide(prs, "Approach", 4)
    slide_title(slide, "One reproducible pipeline from data to decision support")
    steps = [
        ("1", "Prepare", "Clean data, remove identifiers and protected inputs", TEAL),
        ("2", "Compare", "Train four standalone classifiers on the same split", PURPLE),
        ("3", "Validate", "Rank with ROC-AUC, precision, recall and F1", AMBER),
        ("4", "Combine", "Test a calibrated Logistic Regression + SVM hybrid", CORAL),
        ("5", "Apply", "Browser-local explorer for synthetic profiles", TEAL),
    ]
    for index, (step, label, note, accent) in enumerate(steps):
        x = 0.75 + index * 2.38
        add_rect(slide, x, 2.05, 1.72, 3.55, NAVY_2, True, LINE)
        add_rect(slide, x + 0.2, 2.32, 0.48, 0.48, accent, True)
        add_text(slide, step, x + 0.2, 2.45, 0.48, 0.15, 10, NAVY, True, PP_ALIGN.CENTER)
        add_text(slide, label, x + 0.2, 3.1, 1.25, 0.28, 16, WHITE, True)
        add_text(slide, note, x + 0.2, 3.72, 1.28, 1.1, 11, MUTED)
        if index < 4:
            add_text(slide, ">", x + 1.85, 3.55, 0.3, 0.3, 20, MUTED, True, PP_ALIGN.CENTER)
    add_text(slide, "70% training | 30% held-out testing | 5-fold validation inside the training set", 0.77, 6.15, 11.3, 0.3, 14, TEAL, True, PP_ALIGN.CENTER)

    # 05 Dataset
    slide = base_slide(prs, "Dataset", 5)
    slide_title(slide, "IBM HR Attrition dataset: a controlled academic dataset")
    metric_card(slide, 0.75, 1.9, 2.6, "Records", "1,470", "Synthetic employee rows", TEAL)
    metric_card(slide, 3.63, 1.9, 2.6, "Target", "Attrition", "Yes / No classification", PURPLE)
    metric_card(slide, 6.51, 1.9, 2.6, "Split", "70 / 30", "1,029 train | 441 test", AMBER)
    metric_card(slide, 9.39, 1.9, 2.6, "Inputs", "28", "Work-related attributes", CORAL)
    add_rect(slide, 0.75, 3.65, 5.55, 2.3, NAVY_2, True, LINE)
    add_text(slide, "Included input examples", 1.02, 3.95, 4.8, 0.3, 16, TEAL, True)
    add_bullets(slide, ["Overtime, job satisfaction and work-life balance", "Income, role, level, travel and distance", "Tenure, promotion and company-history signals"], 1.02, 4.48, 4.75, 1.0, 14)
    add_rect(slide, 6.62, 3.65, 5.35, 2.3, NAVY_2, True, LINE)
    add_text(slide, "Excluded from prediction", 6.9, 3.95, 4.3, 0.3, 16, CORAL, True)
    add_bullets(slide, ["Employee ID and constant columns", "Gender and Age: reserved for fairness auditing", "Attrition label: prediction target, never an input"], 6.9, 4.48, 4.35, 1.0, 14)

    # 06-10 Experiments
    lr = standalone["Logistic Regression"]
    model_slide(prs, 6, "Experiment 1 | Logistic Regression", "Interpretable probability baseline", ["Accuracy 77.5%: correct labels at the selected 50% cutoff", "Recall 69.0%: highest coverage, finding about 7 in 10 attrition cases", "ROC-AUC 0.8136: strong risk ranking across thresholds"], ["Precision 38.9%: many risk flags are false positives", "F1 0.4975: only a moderate precision-recall balance"], {"accuracy": lr["test_accuracy"], "precision": lr["test_precision"], "roc": lr["test_roc_auc"], "recall": lr["test_recall"], "f1": lr["test_f1"]}, TEAL)
    tree = standalone["Decision Tree"]
    model_slide(prs, 7, "Experiment 2 | Decision Tree", "Simple if/then split logic", ["Accuracy 70.8%: correct labels at the selected 50% cutoff", "Recall 43.7%: detects some attrition cases for review", "Simple if/then logic: easy to inspect alongside the metrics"], ["Precision 25.8%: only about 1 in 4 risk flags is correct", "F1 0.3246 and ROC-AUC 0.6271: weak balance and ranking"], {"accuracy": tree["test_accuracy"], "precision": tree["test_precision"], "roc": tree["test_roc_auc"], "recall": tree["test_recall"], "f1": tree["test_f1"]}, AMBER)
    forest = standalone["Random Forest"]
    model_slide(prs, 8, "Experiment 3 | Random Forest", "Many decision trees vote together", ["Accuracy 83.2%: strong correct-label rate at the 50% cutoff", "Precision 46.0%: flags are more reliable than the simpler baselines", "ROC-AUC 0.7723: useful risk ranking beyond one cutoff"], ["Recall 23.9%: misses about 3 in 4 attrition cases", "F1 0.3148: weak precision-recall balance despite high accuracy"], {"accuracy": forest["test_accuracy"], "precision": forest["test_precision"], "roc": forest["test_roc_auc"], "recall": forest["test_recall"], "f1": forest["test_f1"]}, PURPLE)
    svm = standalone["SVM (RBF)"]
    model_slide(prs, 9, "Experiment 4 | RBF Support Vector Machine", "Finds curved boundaries between risk patterns", ["Accuracy 81.6%: strong correct-label rate at the 50% cutoff", "Recall 60.6%: finds about 6 in 10 attrition cases", "F1 0.5150: best standalone precision-recall balance"], ["Precision 44.8%: more than half of risk flags are still false positives", "ROC-AUC 0.7996: ranks risk slightly below Logistic Regression"], {"accuracy": svm["test_accuracy"], "precision": svm["test_precision"], "roc": svm["test_roc_auc"], "recall": svm["test_recall"], "f1": svm["test_f1"]}, CORAL)
    model_slide(prs, 10, "Experiment 5 | Hybrid Model", "Logistic Regression + calibrated RBF SVM", ["Accuracy 85.5%: best correct-label rate at the 50% cutoff", "F1 0.5556: best balance of precision and recall", "ROC-AUC 0.8194: strongest overall risk ranking"], ["Recall 56.3%: still misses about 4 in 10 attrition cases", "Precision 54.8%: nearly half of risk flags need human validation"], {"accuracy": hybrid_metrics["accuracy"], "precision": hybrid_metrics["precision"], "roc": hybrid_metrics["roc_auc"], "recall": hybrid_metrics["recall"], "f1": hybrid_metrics["f1"]}, TEAL)

    # 11 LLM cost
    slide = base_slide(prs, "LLM Cost Analysis", 11)
    slide_title(slide, "LLMs are costed as explanation assistants, not attrition scorers", "Cost estimates use local token counts; no LLM API calls were made.")
    table(slide, ["Model", "Input / MTok", "Output / MTok", "30-row pilot", "441-row hold-out"], [
        ["GPT-5.6 Terra", "$2.00", "$12.00", f"${gpt_cost['pilot_token_estimate']['estimated_cost_usd']:.3f}", f"${gpt_cost['full_holdout_projection']['estimated_cost_usd']:.3f}"],
        ["Claude Sonnet 4.6", "$3.00", "$15.00", f"${sonnet_cost['pilot_token_estimate']['estimated_cost_usd']:.3f}", f"${sonnet_cost['full_holdout_projection']['estimated_cost_usd']:.3f}"],
    ], 0.75, 2.0, [2.65, 1.8, 1.9, 2.1, 2.25], 0.62, 0)
    add_rect(slide, 0.75, 4.45, 5.45, 1.3, NAVY_2, True, LINE)
    add_text(slide, "Cost recommendation", 1.02, 4.72, 2.8, 0.24, 12, TEAL, True)
    add_text(slide, "GPT-5.6 Terra is about 33% lower cost", 1.02, 5.05, 4.7, 0.3, 17, WHITE, True)
    add_rect(slide, 6.55, 4.45, 5.45, 1.3, NAVY_2, True, LINE)
    add_text(slide, "Boundary", 6.82, 4.72, 2.8, 0.24, 12, CORAL, True)
    add_text(slide, "Use LLMs for controlled aggregate explanations only", 6.82, 5.05, 4.8, 0.3, 16, WHITE, True)

    # 12 Result
    slide = base_slide(prs, "Result", 12)
    slide_title(slide, "Recommended operating model: selected scoring + constrained LLM explanation")
    add_rect(slide, 0.75, 1.95, 6.0, 3.9, NAVY_2, True, LINE)
    add_text(slide, "1. Score with the Hybrid", 1.05, 2.27, 4.7, 0.3, 19, TEAL, True)
    add_text(slide, f"{hybrid_weights['logistic_regression']:.0%} Logistic Regression + {hybrid_weights['calibrated_svm']:.0%} calibrated RBF SVM", 1.05, 2.78, 4.9, 0.35, 15, WHITE, True)
    bar(slide, "Precision", hybrid_metrics["precision"], 0.7, 1.05, 3.55, 3.2, TEAL, f"{hybrid_metrics['precision']:.1%}")
    bar(slide, "ROC-AUC", hybrid_metrics["roc_auc"], 0.9, 1.05, 4.1, 3.2, PURPLE, f"{hybrid_metrics['roc_auc']:.4f}")
    bar(slide, "Accuracy", hybrid_metrics["accuracy"], 1.0, 1.05, 4.65, 3.2, AMBER, f"{hybrid_metrics['accuracy']:.1%}")
    add_text(slide, "Evaluate model ranking with held-out ROC-AUC.", 1.05, 5.15, 4.8, 0.24, 12, MUTED)
    add_rect(slide, 7.05, 1.95, 4.95, 3.9, NAVY_2, True, LINE)
    add_text(slide, "2. Explain with GPT-5.6", 7.35, 2.27, 4.1, 0.3, 19, AMBER, True)
    add_bullets(slide, ["Lowest estimated LLM cost", "Use for human-readable, aggregate summaries", "Never replace model scoring or make employment decisions"], 7.35, 2.9, 3.95, 1.55, 14)
    add_text(slide, "The hybrid ranks risk. The LLM explains approved aggregate findings.", 7.35, 5.12, 3.95, 0.42, 12, MUTED)

    # 13 Applications
    slide = base_slide(prs, "Application Areas", 13)
    slide_title(slide, "Where the output can support better workforce planning")
    applications = [
        ("Retention planning", "Spot aggregate pressure patterns and plan voluntary support.", TEAL),
        ("Capacity planning", "Anticipate knowledge-transfer and staffing contingencies.", PURPLE),
        ("Data quality", "Identify missing or low-value fields before scaling collection.", AMBER),
        ("Scenario analysis", "Explore how workforce factors change aggregate risk bands.", CORAL),
    ]
    for index, (title, detail, accent) in enumerate(applications):
        x = 0.75 + (index % 2) * 5.85
        y = 1.95 + (index // 2) * 2.05
        add_rect(slide, x, y, 5.35, 1.62, NAVY_2, True, LINE)
        add_rect(slide, x + 0.24, y + 0.28, 0.42, 0.42, accent, True)
        add_text(slide, str(index + 1), x + 0.24, y + 0.38, 0.42, 0.12, 8, NAVY, True, PP_ALIGN.CENTER)
        add_text(slide, title, x + 0.88, y + 0.25, 3.8, 0.25, 16, WHITE, True)
        add_text(slide, detail, x + 0.88, y + 0.72, 3.9, 0.45, 12, MUTED)
    add_text(slide, "Not for hiring, firing, promotion, compensation, discipline, or individual adverse action.", 0.75, 6.3, 11.2, 0.3, 13, CORAL, True, PP_ALIGN.CENTER)

    # 14 Application
    slide = base_slide(prs, "Our Application", 14)
    slide_title(slide, "A browser-local Employee Attrition Risk Explorer")
    add_rect(slide, 0.75, 1.95, 7.3, 4.15, color("102A43"), True, LINE)
    add_rect(slide, 1.05, 2.25, 6.7, 0.45, color("1E4D73"), True)
    add_text(slide, "Employee Attrition Risk Explorer", 1.28, 2.37, 4.4, 0.16, 11, WHITE, True)
    for index, label in enumerate(("Hybrid model", "Workforce profile", "Risk estimate")):
        add_rect(slide, 1.08, 3.03 + index * 0.76, 2.2, 0.48, NAVY_2, True, LINE)
        add_text(slide, label, 1.25, 3.2 + index * 0.76, 1.7, 0.15, 10, MUTED)
    add_rect(slide, 3.65, 3.03, 3.72, 2.0, NAVY_2, True, LINE)
    add_text(slide, "86.4%", 4.55, 3.52, 1.8, 0.4, 29, TEAL, True, PP_ALIGN.CENTER)
    add_text(slide, "Selected model accuracy", 4.25, 4.1, 2.55, 0.22, 11, MUTED, False, PP_ALIGN.CENTER)
    add_text(slide, "Profile inputs stay in the browser", 4.0, 4.62, 3.0, 0.2, 10, WHITE, True, PP_ALIGN.CENTER)
    add_rect(slide, 8.5, 2.05, 3.5, 3.95, NAVY_2, True, LINE)
    add_text(slide, "What it shows", 8.8, 2.4, 2.75, 0.25, 17, TEAL, True)
    add_bullets(slide, ["Five selectable classifier views", "Metrics and risk-band distribution", "Dynamic synthetic profile scoring", "Classifier-specific attribute impact"], 8.8, 2.98, 2.7, 1.75, 13)
    add_text(slide, "Open application", 8.8, 5.18, 2.0, 0.2, 10, MUTED, True)
    add_text(slide, APP_URL, 8.8, 5.46, 2.7, 0.42, 8, TEAL, link=APP_URL)

    # 15 Conclusion
    slide = base_slide(prs, "Conclusion", 15)
    slide_title(slide, "Three takeaways")
    takeaways = [
        ("1", "Measure beyond accuracy", "ROC-AUC, precision, recall and F1 reveal different trade-offs for an imbalanced attrition dataset.", TEAL),
        ("2", "Use ROC-AUC for ranking", "Compare classifiers by held-out ROC-AUC; use recall and precision to understand the threshold trade-off.", PURPLE),
        ("3", "Keep people in control", "Use results for aggregate planning and voluntary support, never for automated employment decisions.", CORAL),
    ]
    for index, (number, title, detail, accent) in enumerate(takeaways):
        y = 1.95 + index * 1.45
        add_rect(slide, 0.75, y, 11.25, 1.12, NAVY_2, True, LINE)
        add_rect(slide, 1.02, y + 0.26, 0.55, 0.55, accent, True)
        add_text(slide, number, 1.02, y + 0.42, 0.55, 0.15, 10, NAVY, True, PP_ALIGN.CENTER)
        add_text(slide, title, 1.88, y + 0.22, 3.4, 0.25, 16, WHITE, True)
        add_text(slide, detail, 1.88, y + 0.62, 8.9, 0.25, 12, MUTED)
    add_text(slide, "Next step: validate only with approved, representative data under privacy, legal and fairness review.", 0.75, 6.4, 11.3, 0.3, 13, AMBER, True, PP_ALIGN.CENTER)

    # 16 Appendix / Q&A
    slide = base_slide(prs, "Appendix", 16)
    slide_title(slide, "Questions? | Resources to reproduce the study")
    table(slide, ["Resource", "What it contains", "Link"], [
        ["Colab notebook", "Classifier study and simplified 70/30 workflow", COLAB_URL],
        ["GitHub repository", "Public source: models, notebook generator and app code", GITHUB_URL],
        ["Dataset source", "IBM synthetic HR Attrition dataset", DATASET_URL],
        ["Live application", "Browser-local hybrid explorer", APP_URL],
    ], 0.75, 1.85, [2.15, 4.25, 4.85], 0.72)
    add_rect(slide, 0.75, 5.4, 11.25, 0.75, NAVY_2, True, LINE)
    add_text(slide, "Thank you", 1.05, 5.63, 2.0, 0.25, 20, TEAL, True)
    add_text(slide, "Open the repository for reproducible code and the notebook for the full study workflow.", 3.1, 5.7, 7.8, 0.18, 11, MUTED)

    # 17 Five-model metric summary
    slide = base_slide(prs, "Model Comparison", 17)
    slide_title(slide, "Five-model evaluation summary", "Held-out test set: Accuracy, Precision, Recall, and F1 use a 0.50 probability threshold.")
    table(slide, ["Model", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC", "Commentary"], [
        ["Logistic Regression", f"{lr['test_accuracy']:.1%}", f"{lr['test_precision']:.1%}", f"{lr['test_recall']:.1%}", f"{lr['test_f1']:.4f}", f"{lr['test_roc_auc']:.4f}", "High recall; lower precision."],
        ["Decision Tree", f"{tree['test_accuracy']:.1%}", f"{tree['test_precision']:.1%}", f"{tree['test_recall']:.1%}", f"{tree['test_f1']:.4f}", f"{tree['test_roc_auc']:.4f}", "Simple baseline; weakest ROC-AUC."],
        ["Random Forest", f"{forest['test_accuracy']:.1%}", f"{forest['test_precision']:.1%}", f"{forest['test_recall']:.1%}", f"{forest['test_f1']:.4f}", f"{forest['test_roc_auc']:.4f}", "Strong accuracy; lowest recall."],
        ["RBF SVM", f"{svm['test_accuracy']:.1%}", f"{svm['test_precision']:.1%}", f"{svm['test_recall']:.1%}", f"{svm['test_f1']:.4f}", f"{svm['test_roc_auc']:.4f}", "Balanced standalone alternative."],
        ["Hybrid", f"{hybrid_metrics['accuracy']:.1%}", f"{hybrid_metrics['precision']:.1%}", f"{hybrid_metrics['recall']:.1%}", f"{hybrid_metrics['f1']:.4f}", f"{hybrid_metrics['roc_auc']:.4f}", "Best ROC-AUC and F1; selected blend."],
    ], 0.75, 1.95, [1.55, 1.05, 1.05, 1.05, 0.9, 1.05, 4.0], 0.62)
    add_text(slide, "ROC-AUC compares risk ranking across thresholds. The other four metrics describe the 0.50 decision threshold.", 0.78, 6.15, 11.4, 0.25, 12, MUTED, False, PP_ALIGN.CENTER)

    prs.save(OUTPUT)
    print(f"Created {OUTPUT}")


if __name__ == "__main__":
    main()
