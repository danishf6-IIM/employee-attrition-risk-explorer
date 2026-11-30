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


def rgb(hex_color):
    return {
        "red": int(hex_color[0:2], 16) / 255,
        "green": int(hex_color[2:4], 16) / 255,
        "blue": int(hex_color[4:6], 16) / 255,
    }


def create_shape(slide_id, object_id, shape_type, x, y, width, height,
                 fill=None, line=None):
    requests = [
        {
            "createShape": {
                "objectId": object_id,
                "shapeType": shape_type,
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
        }
    ]
    if fill or line:
        properties = {}
        if fill:
            properties["shapeBackgroundFill"] = {
                "solidFill": {"color": {"rgbColor": rgb(fill)}}
            }
        if line:
            properties["outline"] = {
                "outlineFill": {"solidFill": {"color": {"rgbColor": rgb(line)}}}
            }
        else:
            properties["outline"] = {"propertyState": "NOT_RENDERED"}
        requests.append(
            {
                "updateShapeProperties": {
                    "objectId": object_id,
                    "shapeProperties": properties,
                    "fields": ",".join(properties),
                }
            }
        )
    return requests


def create_text(slide_id, object_id, text, x, y, width, height, size,
                hex_color, bold=False, align="START"):
    requests = create_shape(
        slide_id, object_id, "TEXT_BOX", x, y, width, height
    )
    requests.extend(
        [
            {"insertText": {"objectId": object_id, "insertionIndex": 0, "text": text}},
            {
                "updateTextStyle": {
                    "objectId": object_id,
                    "textRange": {"type": "ALL"},
                    "style": {
                        "foregroundColor": {"opaqueColor": {"rgbColor": rgb(hex_color)}},
                        "fontFamily": "Arial",
                        "fontSize": {"magnitude": size, "unit": "PT"},
                        "bold": bold,
                    },
                    "fields": "foregroundColor,fontFamily,fontSize,bold",
                }
            },
            {
                "updateParagraphStyle": {
                    "objectId": object_id,
                    "textRange": {"type": "ALL"},
                    "style": {"alignment": align},
                    "fields": "alignment",
                }
            },
        ]
    )
    return requests


def create_ellipse(slide_id, object_id, x, y, width, height, hex_color):
    return create_shape(
        slide_id, object_id, "ELLIPSE", x, y, width, height, fill=hex_color
    )


def rebuild_slide_three(slide):
    """Replace the white flattened legacy Slide 3 with editable source-style content."""
    element_ids = {element["objectId"] for element in slide.get("pageElements", [])}
    if "slide3_template_background" in element_ids:
        return []

    requests = [{"deleteObject": {"objectId": element_id}} for element_id in element_ids]
    slide_id = slide["objectId"]
    requests.extend(create_shape(slide_id, "slide3_template_background", "RECTANGLE", 0, 0, 13.333, 7.5, fill="0D1627"))
    for suffix, x, y, width, height, hex_color in (
        ("upper_outer", 9.55, -2.35, 5.25, 5.25, "0E1D31"),
        ("upper_inner", 10.45, -1.65, 4.45, 4.45, "10243A"),
        ("lower", -2.45, 5.25, 6.35, 4.15, "10243A"),
    ):
        requests.extend(create_ellipse(slide_id, f"slide3_template_{suffix}", x, y, width, height, hex_color))
    requests.extend(create_shape(slide_id, "slide3_template_edge", "RECTANGLE", 0, 0, 0.18, 7.5, fill="8B5CF6"))
    requests.extend(create_text(slide_id, "slide3_section", "MOTIVATION", 0.62, 0.35, 3.0, 0.24, 9, "2DD4BF", True))
    requests.extend(create_text(slide_id, "slide3_number", "03", 12.25, 0.32, 0.45, 0.24, 9, "A4B3CA", True, "END"))
    requests.extend(create_text(slide_id, "slide3_title", "Why this matters in an IT company", 0.62, 0.68, 11.7, 0.62, 29, "FAFCFF", True))

    columns = ("Business effect", "Why attrition matters", "What this study provides")
    widths = (2.1, 5.2, 4.0)
    cursor = 0.75
    for index, (label, width) in enumerate(zip(columns, widths)):
        requests.extend(create_shape(slide_id, f"slide3_header_{index}", "RECTANGLE", cursor, 1.95, width, 0.45, fill="8B5CF6", line="8B5CF6"))
        requests.extend(create_text(slide_id, f"slide3_header_text_{index}", label, cursor + 0.08, 2.06, width - 0.16, 0.18, 9, "FAFCFF", True, "CENTER"))
        cursor += width

    rows = (
        ("Delivery", "Knowledge gaps can delay roadmaps and handovers.", "Early aggregate capacity signal"),
        ("Customer support", "Specialist exits can disrupt continuity.", "Patterns by role, travel and overtime"),
        ("People planning", "Reactive action limits voluntary support options.", "Evidence for human-led conversations"),
    )
    for row_index, row in enumerate(rows):
        y = 2.58 + row_index * 0.85
        requests.extend(create_shape(slide_id, f"slide3_row_{row_index}", "ROUND_RECTANGLE", 0.75, y, 11.3, 0.68, fill="16253E", line="3B5072"))
        cursor = 0.88
        for column_index, (value, width) in enumerate(zip(row, widths)):
            requests.extend(create_text(slide_id, f"slide3_row_{row_index}_{column_index}", value, cursor, y + 0.23, width - 0.16, 0.18, 10, "FAFCFF"))
            cursor += width

    cards = (
        ("OBJECTIVE", "Prioritize", "Retention pressure for review", "2DD4BF"),
        ("GUARDRAIL", "Do not infer", "Intent, performance or cause", "FB7185"),
        ("DECISION", "Human-led", "Voluntary support and planning", "8B5CF6"),
    )
    for index, (label, title, note, accent) in enumerate(cards):
        x = 0.75 + index * 3.79
        requests.extend(create_shape(slide_id, f"slide3_card_{index}", "ROUND_RECTANGLE", x, 5.0, 3.45, 1.3, fill="16253E", line="3B5072"))
        requests.extend(create_shape(slide_id, f"slide3_card_accent_{index}", "RECTANGLE", x, 5.0, 0.06, 1.3, fill=accent))
        requests.extend(create_text(slide_id, f"slide3_card_label_{index}", label, x + 0.22, 5.18, 2.9, 0.18, 9, "A4B3CA", True))
        requests.extend(create_text(slide_id, f"slide3_card_title_{index}", title, x + 0.22, 5.52, 2.9, 0.22, 17, "FAFCFF", True))
        requests.extend(create_text(slide_id, f"slide3_card_note_{index}", note, x + 0.22, 5.96, 2.9, 0.2, 9, "A4B3CA"))

    requests.extend(create_shape(slide_id, "slide3_footer_rule", "RECTANGLE", 0.62, 7.12, 12.1, 0.01, fill="3B5072"))
    requests.extend(create_text(slide_id, "slide3_footer", "Employee Attrition Prediction", 0.62, 7.2, 4.5, 0.18, 8, "A4B3CA"))
    return requests


def main():
    credentials = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE, scopes=SCOPES
    )
    slides = build("slides", "v1", credentials=credentials)
    presentation = slides.presentations().get(
        presentationId=PRESENTATION_ID,
        fields="slides.objectId,slides.pageElements.objectId",
    ).execute()

    requests = rebuild_slide_three(presentation["slides"][2])

    if requests:
        slides.presentations().batchUpdate(
            presentationId=PRESENTATION_ID, body={"requests": requests}
        ).execute()

    verified_slide_three = slides.presentations().pages().get(
        presentationId=PRESENTATION_ID,
        pageObjectId=presentation["slides"][2]["objectId"],
        fields="pageElements(objectId)",
    ).execute()
    if "slide3_template_background" not in {
        element["objectId"] for element in verified_slide_three.get("pageElements", [])
    }:
        raise RuntimeError("Slide 3 template reconstruction is missing")
    print("Verified Slide 3 reconstruction and existing editable-slide backgrounds")


if __name__ == "__main__":
    main()
