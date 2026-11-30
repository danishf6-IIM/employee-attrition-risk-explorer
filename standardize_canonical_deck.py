"""Apply the reusable Slide 2 visual system behind canonical-deck content."""

from pathlib import Path

from google.oauth2 import service_account
from googleapiclient.discovery import build


PRESENTATION_ID = "1kZ7jycugRcqGUzDt0jjctSmxHBp-Jszjp-i_01toMno"
SERVICE_ACCOUNT_FILE = (
    Path(__file__).parent.parent
    / "credentials"
    / "program-review-496206-32b7fb013b80.json"
)
SCOPES = ["https://www.googleapis.com/auth/presentations"]
EMU_PER_INCH = 914400


def emu(value):
    return value * EMU_PER_INCH


def create_ellipse(slide_id, object_id, x, y, width, height, hex_color):
    return [
        {
            "createShape": {
                "objectId": object_id,
                "shapeType": "ELLIPSE",
                "elementProperties": {
                    "pageObjectId": slide_id,
                    "size": {
                        "width": {"magnitude": emu(width), "unit": "EMU"},
                        "height": {"magnitude": emu(height), "unit": "EMU"},
                    },
                    "transform": {
                        "scaleX": 1,
                        "scaleY": 1,
                        "translateX": emu(x),
                        "translateY": emu(y),
                        "unit": "EMU",
                    },
                },
            }
        },
        {
            "updateShapeProperties": {
                "objectId": object_id,
                "shapeProperties": {
                    "shapeBackgroundFill": {
                        "solidFill": {
                            "color": {
                                "rgbColor": {
                                    "red": int(hex_color[0:2], 16) / 255,
                                    "green": int(hex_color[2:4], 16) / 255,
                                    "blue": int(hex_color[4:6], 16) / 255,
                                }
                            }
                        }
                    },
                    "outline": {"propertyState": "NOT_RENDERED"},
                },
                "fields": "shapeBackgroundFill,outline",
            }
        },
    ]


def main():
    credentials = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE, scopes=SCOPES
    )
    slides = build("slides", "v1", credentials=credentials)
    presentation = slides.presentations().get(
        presentationId=PRESENTATION_ID,
        fields="slides.objectId,slides.pageElements.objectId",
    ).execute()

    # Slides 1-5 are approved flattened exports. Slides 6 onward retain editable
    # content, so only they receive reusable background decoration.
    requests = []
    for index, slide in enumerate(presentation["slides"][5:], start=6):
        existing_ids = {element["objectId"] for element in slide.get("pageElements", [])}
        created_ids = []
        for suffix, x, y, width, height, hex_color in (
            ("upper_outer", 9.55, -2.35, 5.25, 5.25, "0E1D31"),
            ("upper_inner", 10.45, -1.65, 4.45, 4.45, "10243A"),
            ("lower", -2.45, 5.25, 6.35, 4.15, "10243A"),
        ):
            object_id = f"slide{index}_template_{suffix}"
            if object_id not in existing_ids:
                created_ids.append(object_id)
                requests.extend(
                    create_ellipse(
                        slide["objectId"], object_id, x, y, width, height, hex_color
                    )
                )
        if created_ids:
            requests.append(
                {
                    "updatePageElementsZOrder": {
                        "pageElementObjectIds": created_ids,
                        "operation": "SEND_TO_BACK",
                    }
                }
            )

    if requests:
        slides.presentations().batchUpdate(
            presentationId=PRESENTATION_ID, body={"requests": requests}
        ).execute()

    verified = slides.presentations().get(
        presentationId=PRESENTATION_ID,
        fields="slides.objectId,slides.pageElements.objectId",
    ).execute()
    editable_slides = verified["slides"][5:]
    missing = []
    for index, slide in enumerate(editable_slides, start=6):
        element_ids = {element["objectId"] for element in slide["pageElements"]}
        expected = {
            f"slide{index}_template_upper_outer",
            f"slide{index}_template_upper_inner",
            f"slide{index}_template_lower",
        }
        if not expected.issubset(element_ids):
            missing.append(index)
    if missing:
        raise RuntimeError(f"Missing template elements on slides: {missing}")
    print(f"Verified Slide 2 background system on {len(editable_slides)} editable slides")


if __name__ == "__main__":
    main()
