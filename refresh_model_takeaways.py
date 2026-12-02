"""Replace generic model-slide copy with metric-specific interpretations."""

from google.oauth2 import service_account
from googleapiclient.discovery import build

from refresh_model_metric_cards import PRESENTATION_ID, ROOT
from standardize_canonical_deck import create_shape, create_text, emu


SERVICE_ACCOUNT_FILE = ROOT.parent / "credentials" / "program-review-496206-32b7fb013b80.json"
SCOPES = ["https://www.googleapis.com/auth/presentations"]
PANEL_MIN_Y = emu(3.60)
PANEL_MAX_Y = emu(6.20)

SLIDE_COPY = {
    "p6": {
        "accent": "2DD4BF",
        "helps": [
            "Accuracy 77.5%: correct labels at the 50% cutoff",
            "Recall 69.0%: finds about 7 in 10 attrition cases",
            "ROC-AUC 0.8136: strong risk ranking across thresholds",
        ],
        "tradeoffs": [
            "Precision 38.9%: many risk flags are false positives",
            "F1 0.4975: only a moderate precision-recall balance",
        ],
    },
    "p7": {
        "accent": "FBBF24",
        "helps": [
            "Accuracy 70.8%: correct labels at the 50% cutoff",
            "Recall 43.7%: identifies about 4 in 10 attrition cases",
            "Simple decision path: each prediction is easy to inspect",
        ],
        "tradeoffs": [
            "Precision 25.8%: only about 1 in 4 risk flags is correct",
            "F1 0.3246 and ROC-AUC 0.6271: weak balance and ranking",
        ],
    },
    "p8": {
        "accent": "8B5CF6",
        "helps": [
            "Accuracy 83.2%: strong correct-label rate at the cutoff",
            "Precision 46.0%: more reliable flags than simpler baselines",
            "ROC-AUC 0.7723: useful risk ranking beyond one cutoff",
        ],
        "tradeoffs": [
            "Recall 23.9%: misses about 3 in 4 attrition cases",
            "F1 0.3148: weak precision-recall balance despite accuracy",
        ],
    },
    "p9": {
        "accent": "FB7185",
        "helps": [
            "Accuracy 81.6%: strong correct-label rate at the cutoff",
            "Recall 60.6%: finds about 6 in 10 attrition cases",
            "F1 0.5150: best standalone precision-recall balance",
        ],
        "tradeoffs": [
            "Precision 44.8%: more than half of flags are false positives",
            "ROC-AUC 0.7996: ranks risk below Logistic Regression",
        ],
    },
    "p10": {
        "accent": "2DD4BF",
        "helps": [
            "Accuracy 85.5%: best correct-label rate at the cutoff",
            "F1 0.5556: best precision-recall balance",
            "ROC-AUC 0.8194: strongest overall risk ranking",
        ],
        "tradeoffs": [
            "Recall 56.3%: still misses about 4 in 10 attrition cases",
            "Precision 54.8%: nearly half of flags need human validation",
        ],
    },
}


def bullet_text(items):
    return "\n".join(f"• {item}" for item in items)


def panel_requests(slide_id, copy):
    requests = []
    for suffix, x, width, title, items, title_color in (
        ("helps", 0.75, 5.55, "Where the metrics help", copy["helps"], copy["accent"]),
        ("tradeoffs", 6.62, 5.35, "Metric trade-offs", copy["tradeoffs"], "FBBF24"),
    ):
        requests.extend(create_shape(slide_id, f"{slide_id}_{suffix}_panel", "ROUND_RECTANGLE", x, 3.65, width, 2.45, fill="16253E", line="3B5072"))
        requests.extend(create_text(slide_id, f"{slide_id}_{suffix}_title", title, x + 0.27, 3.92, width - 0.6, 0.3, 16, title_color, True))
        requests.extend(create_text(slide_id, f"{slide_id}_{suffix}_text", bullet_text(items), x + 0.27, 4.35, width - 0.6, 1.55, 11, "FAFCFF"))
    return requests


def main():
    credentials = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE, scopes=SCOPES
    )
    slides = build("slides", "v1", credentials=credentials)
    requests = []
    for slide_id, copy in SLIDE_COPY.items():
        page = slides.presentations().pages().get(
            presentationId=PRESENTATION_ID,
            pageObjectId=slide_id,
            fields="pageElements(objectId,transform)",
        ).execute()
        existing_ids = {element["objectId"] for element in page.get("pageElements", [])}
        if f"{slide_id}_helps_panel" in existing_ids:
            continue
        for element in page.get("pageElements", []):
            y = element.get("transform", {}).get("translateY", -1)
            if PANEL_MIN_Y <= y <= PANEL_MAX_Y:
                requests.append({"deleteObject": {"objectId": element["objectId"]}})
        requests.extend(panel_requests(slide_id, copy))

    if requests:
        slides.presentations().batchUpdate(
            presentationId=PRESENTATION_ID, body={"requests": requests}
        ).execute()

    for slide_id in SLIDE_COPY:
        page = slides.presentations().pages().get(
            presentationId=PRESENTATION_ID,
            pageObjectId=slide_id,
            fields="pageElements(objectId)",
        ).execute()
        element_ids = {element["objectId"] for element in page.get("pageElements", [])}
        if not {f"{slide_id}_helps_panel", f"{slide_id}_tradeoffs_panel"}.issubset(element_ids):
            raise RuntimeError(f"Metric interpretation panels missing from {slide_id}")
    print("Verified metric interpretation panels on slides 6-10")


if __name__ == "__main__":
    main()
