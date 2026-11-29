"""Create a two-page, forward-looking employee attrition project proposal."""

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).parent
OUTPUT = ROOT / "Employee_Attrition_Project_Proposal.docx"
NAVY = "17324D"
TEAL = "087E8B"
GRAY = "4D5866"
PALE = "EAF3F8"


def shade(cell, color):
    properties = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), color)
    properties.append(shading)


def add_run(paragraph, text, size=10, bold=False, color=GRAY):
    run = paragraph.add_run(text)
    run.font.name = "Aptos"
    run.font.size = Pt(size)
    run.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)
    return run


def add_hyperlink(paragraph, text, url):
    relationship_id = paragraph.part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), relationship_id)
    run = OxmlElement("w:r")
    properties = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), TEAL)
    properties.append(color)
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    properties.append(underline)
    run.append(properties)
    value = OxmlElement("w:t")
    value.text = text
    run.append(value)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def add_section(document, title, bullets):
    heading = document.add_paragraph()
    heading.paragraph_format.space_before = Pt(8)
    heading.paragraph_format.space_after = Pt(3)
    add_run(heading, title.upper(), size=11, bold=True, color=TEAL)
    for item in bullets:
        paragraph = document.add_paragraph(style="List Bullet")
        paragraph.paragraph_format.left_indent = Inches(0.2)
        paragraph.paragraph_format.first_line_indent = Inches(-0.15)
        paragraph.paragraph_format.space_after = Pt(2)
        paragraph.paragraph_format.line_spacing = 1.05
        add_run(paragraph, item, size=9.5)


def main():
    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(0.55)
    section.bottom_margin = Inches(0.55)
    section.left_margin = Inches(0.7)
    section.right_margin = Inches(0.7)
    document.styles["Normal"].font.name = "Aptos"
    document.styles["Normal"].font.size = Pt(9.5)

    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_after = Pt(2)
    add_run(title, "EMPLOYEE ATTRITION PREDICTION", size=20, bold=True, color=NAVY)
    subtitle = document.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.paragraph_format.space_after = Pt(10)
    add_run(subtitle, "Project Proposal | AI and Data Science Course", size=10, color=TEAL)

    callout = document.add_table(rows=1, cols=1)
    cell = callout.cell(0, 0)
    shade(cell, PALE)
    cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    cell.paragraphs[0].paragraph_format.space_after = Pt(0)
    add_run(cell.paragraphs[0], "A responsible AI prototype to identify workforce patterns associated with voluntary attrition and support proactive retention planning.", size=10, bold=True, color=NAVY)

    add_section(document, "Business Proposal", [
        "Address the business challenge of voluntary employee attrition, which can increase hiring cost, disrupt delivery, and reduce continuity of organizational knowledge.",
        "Develop a decision-support prototype that helps HR identify patterns associated with attrition risk before an employee has decided to leave.",
        "Use the insights to prioritize voluntary retention conversations, employee-support programs, and aggregated workforce-planning analysis.",
        "Demonstrate a complete and responsible AI lifecycle: problem framing, data preparation, model development, evaluation, explainability, and web deployment.",
        "Keep human judgment at the centre: the solution will inform supportive interventions, not make employment decisions.",
    ])

    add_section(document, "Data Model", [
        "Use IBM's public synthetic HR Attrition dataset as the project dataset; the target is voluntary Attrition (Yes/No).",
        "Use relevant workforce attributes such as overtime, income, tenure, job satisfaction, business travel, distance from home, promotion history, stock options, and work-life balance.",
        "Exclude employee identifiers and Gender from the predictive inputs to avoid inappropriate use of identifiers and protected attributes in the demonstration.",
        "Prepare numeric data through missing-value handling and categorical data through one-hot encoding in one reproducible machine-learning pipeline.",
        "Train a Random Forest classification model using a stratified 70/30 training and test split so the attrition class is represented in both sets.",
        "Evaluate the model using ROC-AUC, average precision, precision, recall, F1-score, feature importance, and a confusion matrix rather than accuracy alone.",
    ])
    source = document.add_paragraph(style="List Bullet")
    source.paragraph_format.left_indent = Inches(0.2)
    source.paragraph_format.first_line_indent = Inches(-0.15)
    source.paragraph_format.space_after = Pt(2)
    add_run(source, "Source dataset: ", size=9.5, bold=True)
    add_hyperlink(source, "IBM Employee Attrition sample dataset", "https://github.com/IBM/employee-attrition-aif360")

    document.add_page_break()

    add_section(document, "Project Outputs", [
        "A documented business problem statement, analytical approach, and responsible-AI scope for the project.",
        "A cleaned and prepared analysis dataset with reproducible Python training code.",
        "A saved Random Forest model and a structured model-evaluation report.",
        "Feature-importance analysis to help explain which workforce factors most influence the model's predicted risk patterns.",
        "A simple Google Apps Script web application where a user can enter a hypothetical employee profile and receive a predicted probability with Low, Medium, High, or Critical risk bands.",
        "A technical PowerPoint presentation and a project report that explain the model, results, limitations, and governance requirements.",
    ])

    add_section(document, "Assumptions And Responsible Use", [
        "The IBM dataset is synthetic and is used only for academic demonstration; it does not represent a real organization's employees or policies.",
        "The model identifies statistical associations in historical data. It does not establish why an employee may leave and must not be treated as causal evidence.",
        "Any future real-world implementation would require approved data collection, employee privacy notice, legal and HR review, fairness testing, role-based access controls, and ongoing monitoring for drift.",
        "Risk bands are communication aids, not instructions for action. Every interpretation must involve an authorized human reviewer and an appropriate supportive context.",
        "The model must never be used for hiring, firing, promotion, compensation, disciplinary action, or any fully automated or adverse employment decision.",
    ])

    add_section(document, "Expected Value", [
        "For the course, the project will show how AI can be applied end-to-end to a practical HR analytics problem while preserving responsible-use boundaries.",
        "For a future organization, the concept could support more proactive, evidence-informed retention planning when implemented with appropriate governance and human oversight.",
    ])

    footer = document.sections[0].footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_run(footer, "Academic demonstration only | Not for automated employment decisions", size=8, color=GRAY)

    document.save(OUTPUT)
    print(f"Created {OUTPUT}")


if __name__ == "__main__":
    main()
