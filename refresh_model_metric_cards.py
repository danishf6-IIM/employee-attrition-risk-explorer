"""Replace floating F1 labels with five explanatory metric cards in the canonical deck."""

import json
from pathlib import Path

from google.oauth2 import service_account
from googleapiclient.discovery import build

from standardize_canonical_deck import create_shape, create_text, emu


ROOT = Path(__file__).parent
PRESENTATION_ID = "1kZ7jycugRcqGUzDt0jjctSmxHBp-Jszjp-i_01toMno"
SERVICE_ACCOUNT_FILE = ROOT.parent / "credentials" / "program-review-496206-32b7fb013b80.json"
SCOPES = ["https://www.googleapis.com/auth/presentations"]
TOP_METRIC_MIN_Y = emu(1.85)
TOP_METRIC_MAX_Y = emu(3.60)


def metrics_by_slide():
    comparison = json.loads((ROOT / "artifacts" / "classifier_comparison.json").read_text())
    standalone = {item["model"]: item for item in comparison["results"]}
    hybrid = json.loads((ROOT / "artifacts" / "hybrid_model_study.json").read_text())
    hybrid_metrics = hybrid["held_out_test_results"]["hybrid"]
    return {
        "p6": (standalone["Logistic Regression"], "2DD4BF"),
        "p7": (standalone["Decision Tree"], "FBBF24"),
        "p8": (standalone["Random Forest"], "8B5CF6"),
        "p9": (standalone["SVM (RBF)"], "FB7185"),
        "p10": ({
            "test_accuracy": hybrid_metrics["accuracy"],
            "test_precision": hybrid_metrics["precision"],
            "test_recall": hybrid_metrics["recall"],
            "test_f1": hybrid_metrics["f1"],
            "test_roc_auc": hybrid_metrics["roc_auc"],
        }, "2DD4BF"),
    }


def metric_cards(slide_id, metrics, accent):
    card_data = (
        ("Accuracy", f"{metrics['test_accuracy']:.1%}", "Correct labels at the 50% cutoff"),
        ("Precision", f"{metrics['test_precision']:.1%}", "How reliable a risk flag is"),
        ("Recall", f"{metrics['test_recall']:.1%}", "Actual attrition cases found"),
        ("F1", f"{metrics['test_f1']:.4f}", "Balance of precision and recall"),
        ("ROC-AUC", f"{metrics['test_roc_auc']:.4f}", "Risk-ranking quality across thresholds"),
    )
    requests = []
    for index, (label, value, note) in enumerate(card_data):
        x = 0.75 + index * 2.32
        prefix = f"{slide_id}_metric_{label.lower().replace('-', '_')}"
        requests.extend(create_shape(slide_id, f"{prefix}_card", "ROUND_RECTANGLE", x, 1.95, 2.18, 1.45, fill="16253E", line="3B5072"))
        requests.extend(create_shape(slide_id, f"{prefix}_accent", "RECTANGLE", x, 1.95, 0.06, 1.45, fill=accent))
        requests.extend(create_text(slide_id, f"{prefix}_label", label.upper(), x + 0.23, 2.13, 1.82, 0.2, 8, "A4B3CA", True))
        requests.extend(create_text(slide_id, f"{prefix}_value", value, x + 0.23, 2.37, 1.88, 0.35, 20, "FAFCFF", True))
        requests.extend(create_text(slide_id, f"{prefix}_note", note, x + 0.23, 2.91, 1.84, 0.34, 7, "A4B3CA"))
    return requests


def main():
    credentials = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE, scopes=SCOPES
    )
    slides = build("slides", "v1", credentials=credentials)
    requests = []
    for slide_id, (metrics, accent) in metrics_by_slide().items():
        page = slides.presentations().pages().get(
            presentationId=PRESENTATION_ID,
            pageObjectId=slide_id,
            fields="pageElements(objectId,transform)",
        ).execute()
        marker = f"{slide_id}_metric_accuracy_card"
        existing_ids = {element["objectId"] for element in page.get("pageElements", [])}
        if marker in existing_ids:
            continue
        for element in page.get("pageElements", []):
            y = element.get("transform", {}).get("translateY", -1)
            if TOP_METRIC_MIN_Y <= y <= TOP_METRIC_MAX_Y:
                requests.append({"deleteObject": {"objectId": element["objectId"]}})
        requests.extend(metric_cards(slide_id, metrics, accent))

    if requests:
        slides.presentations().batchUpdate(
            presentationId=PRESENTATION_ID, body={"requests": requests}
        ).execute()

    for slide_id in metrics_by_slide():
        page = slides.presentations().pages().get(
            presentationId=PRESENTATION_ID,
            pageObjectId=slide_id,
            fields="pageElements(objectId)",
        ).execute()
        element_ids = {element["objectId"] for element in page.get("pageElements", [])}
        expected = {f"{slide_id}_metric_{label}_card" for label in (
            "accuracy", "precision", "recall", "f1", "roc_auc"
        )}
        if not expected.issubset(element_ids):
            raise RuntimeError(f"Metric cards missing from {slide_id}")
    print("Verified five explanatory metric cards on slides 6-10")


if __name__ == "__main__":
    main()
