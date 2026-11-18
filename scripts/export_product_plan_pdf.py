from __future__ import annotations

import re
import shutil
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "product-plan" / "ai-content-campaign-studio-roadmap.md"
OUTPUT = ROOT / "docs" / "product-plan" / "MARQIVO-Product-Delivery-Plan.pdf"
LEGACY_OUTPUT = ROOT / "docs" / "product-plan" / "AI-Content-Campaign-Studio-Delivery-Plan.pdf"

NAVY = colors.HexColor("#172033")
CORAL = colors.HexColor("#FF5A5F")
BLUE = colors.HexColor("#356AE6")
PALE_BLUE = colors.HexColor("#EEF3FF")
PALE_GREY = colors.HexColor("#F5F7FA")
MID_GREY = colors.HexColor("#667085")
LINE = colors.HexColor("#D9DEE8")


def register_fonts() -> tuple[str, str]:
    candidates = [
        (
            Path("C:/Windows/Fonts/arial.ttf"),
            Path("C:/Windows/Fonts/arialbd.ttf"),
        ),
        (
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ),
    ]
    for regular, bold in candidates:
        if regular.exists() and bold.exists():
            pdfmetrics.registerFont(TTFont("PlanRegular", str(regular)))
            pdfmetrics.registerFont(TTFont("PlanBold", str(bold)))
            return "PlanRegular", "PlanBold"
    return "Helvetica", "Helvetica-Bold"


REGULAR, BOLD = register_fonts()


def inline(text: str) -> str:
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`(.+?)`", r"<font name='Courier'>\1</font>", text)
    return text


class PlanDocTemplate(BaseDocTemplate):
    def __init__(self, filename: str):
        super().__init__(
            filename,
            pagesize=A4,
            leftMargin=17 * mm,
            rightMargin=17 * mm,
            topMargin=18 * mm,
            bottomMargin=17 * mm,
            title="MARQIVO - AI Content Campaign Studio Product Delivery Plan",
            author="Product Delivery Team",
        )
        frame = Frame(
            self.leftMargin,
            self.bottomMargin,
            self.width,
            self.height,
            id="content",
        )
        self.addPageTemplates(PageTemplate(id="main", frames=[frame], onPage=self.decorate))

    def decorate(self, canvas, doc):
        if doc.page == 1:
            return
        canvas.saveState()
        canvas.setStrokeColor(LINE)
        canvas.line(doc.leftMargin, 12 * mm, A4[0] - doc.rightMargin, 12 * mm)
        canvas.setFont(REGULAR, 7.5)
        canvas.setFillColor(MID_GREY)
        canvas.drawString(doc.leftMargin, 8 * mm, "MARQIVO | Product Delivery Plan")
        canvas.drawRightString(A4[0] - doc.rightMargin, 8 * mm, f"{doc.page}")
        canvas.restoreState()


def styles():
    base = getSampleStyleSheet()
    return {
        "cover_title": ParagraphStyle(
            "cover_title", parent=base["Title"], fontName=BOLD, fontSize=27,
            leading=31, textColor=NAVY, alignment=TA_LEFT, spaceAfter=8 * mm,
        ),
        "cover_sub": ParagraphStyle(
            "cover_sub", parent=base["Normal"], fontName=REGULAR, fontSize=12,
            leading=18, textColor=MID_GREY, spaceAfter=4 * mm,
        ),
        "h1": ParagraphStyle(
            "h1", parent=base["Heading1"], fontName=BOLD, fontSize=17,
            leading=21, textColor=NAVY, spaceBefore=7 * mm, spaceAfter=3 * mm,
            keepWithNext=True,
        ),
        "h2": ParagraphStyle(
            "h2", parent=base["Heading2"], fontName=BOLD, fontSize=13,
            leading=17, textColor=BLUE, spaceBefore=5 * mm, spaceAfter=2.5 * mm,
            keepWithNext=True,
        ),
        "h3": ParagraphStyle(
            "h3", parent=base["Heading3"], fontName=BOLD, fontSize=10.5,
            leading=14, textColor=NAVY, spaceBefore=3.5 * mm, spaceAfter=1.5 * mm,
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "body", parent=base["BodyText"], fontName=REGULAR, fontSize=8.8,
            leading=13.1, textColor=NAVY, spaceAfter=2.2 * mm,
        ),
        "bullet": ParagraphStyle(
            "bullet", parent=base["BodyText"], fontName=REGULAR, fontSize=8.6,
            leading=12.6, textColor=NAVY, leftIndent=5 * mm, firstLineIndent=-3.2 * mm,
            bulletIndent=1 * mm, spaceAfter=1.1 * mm,
        ),
        "meta": ParagraphStyle(
            "meta", parent=base["BodyText"], fontName=REGULAR, fontSize=8.5,
            leading=13, textColor=MID_GREY, spaceAfter=1.2 * mm,
        ),
        "table": ParagraphStyle(
            "table", parent=base["BodyText"], fontName=REGULAR, fontSize=6.6,
            leading=8.3, textColor=NAVY,
        ),
        "table_head": ParagraphStyle(
            "table_head", parent=base["BodyText"], fontName=BOLD, fontSize=6.6,
            leading=8.3, textColor=colors.white,
        ),
        "callout": ParagraphStyle(
            "callout", parent=base["BodyText"], fontName=BOLD, fontSize=10,
            leading=15, textColor=NAVY, leftIndent=5 * mm, rightIndent=5 * mm,
            spaceBefore=3 * mm, spaceAfter=3 * mm,
        ),
    }


S = styles()


def build_table(rows: list[list[str]]) -> Table:
    cols = len(rows[0])
    available = A4[0] - 34 * mm
    if cols == 5:
        widths = [18 * mm, 56 * mm, 25 * mm, 24 * mm, available - 123 * mm]
    elif cols == 4:
        widths = [30 * mm, 30 * mm, 46 * mm, available - 106 * mm]
    elif cols == 3:
        widths = [36 * mm, 34 * mm, available - 70 * mm]
    elif cols == 2:
        widths = [42 * mm, available - 42 * mm]
    else:
        widths = [available / cols] * cols
    formatted = []
    for row_index, row in enumerate(rows):
        style = S["table_head"] if row_index == 0 else S["table"]
        formatted.append([Paragraph(inline(cell.strip()), style) for cell in row])
    table = Table(formatted, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.35, LINE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE_GREY]),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return table


def parse_markdown(markdown: str):
    lines = markdown.splitlines()
    story = []
    paragraph: list[str] = []
    table_rows: list[list[str]] = []
    first_h1 = True

    def flush_paragraph():
        if paragraph:
            content = " ".join(line.strip() for line in paragraph).strip()
            if content:
                story.append(Paragraph(inline(content), S["body"]))
            paragraph.clear()

    def flush_table():
        if table_rows:
            if len(table_rows) > 1 and all(set(cell.strip()) <= {"-", ":"} for cell in table_rows[1]):
                del table_rows[1]
            story.append(build_table(table_rows.copy()))
            story.append(Spacer(1, 3 * mm))
            table_rows.clear()

    for raw in lines:
        # Preserve Markdown's two-space hard break so cover metadata remains
        # one clean line per field instead of collapsing into one paragraph.
        line = raw.rstrip("\r")
        if line.startswith("|") and line.endswith("|"):
            flush_paragraph()
            table_rows.append([cell for cell in line[1:-1].split("|")])
            continue
        flush_table()

        if not line.strip():
            flush_paragraph()
            continue
        if line.strip() == "---":
            flush_paragraph()
            story.append(Spacer(1, 3 * mm))
            continue
        if line.startswith("# "):
            flush_paragraph()
            if first_h1:
                story.append(Spacer(1, 22 * mm))
                story.append(Paragraph(inline(line[2:]), S["cover_title"]))
                first_h1 = False
            else:
                story.append(PageBreak())
                story.append(Paragraph(inline(line[2:]), S["h1"]))
            continue
        if line.startswith("## "):
            flush_paragraph()
            title = line[3:]
            if title == "1. Executive decision":
                story.append(PageBreak())
            story.append(Paragraph(inline(title), S["h1"]))
            continue
        if line.startswith("### "):
            flush_paragraph()
            story.append(Paragraph(inline(line[4:]), S["h2"]))
            continue
        if line.startswith("#### "):
            flush_paragraph()
            story.append(Paragraph(inline(line[5:]), S["h3"]))
            continue
        if line.startswith("**") and line.endswith("  "):
            flush_paragraph()
            story.append(Paragraph(inline(line.rstrip()), S["meta"]))
            continue
        bullet = re.match(r"^[-*] (.+)$", line)
        numbered = re.match(r"^(\d+)\. (.+)$", line)
        if bullet:
            flush_paragraph()
            story.append(Paragraph(inline(bullet.group(1)), S["bullet"], bulletText="•"))
            continue
        if numbered:
            flush_paragraph()
            story.append(Paragraph(inline(numbered.group(2)), S["bullet"], bulletText=f"{numbered.group(1)}."))
            continue
        if line.startswith("> "):
            flush_paragraph()
            box = Table([[Paragraph(inline(line[2:]), S["callout"])]], colWidths=[A4[0] - 34 * mm])
            box.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), PALE_BLUE),
                ("BOX", (0, 0), (-1, -1), 0.8, BLUE),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]))
            story.append(box)
            continue
        paragraph.append(line)

    flush_paragraph()
    flush_table()
    return story


def add_cover_elements(story):
    marker = Table([["PRODUCT ROADMAP", "24-WEEK DELIVERY PLAN"]], colWidths=[48 * mm, 55 * mm])
    marker.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), CORAL),
        ("BACKGROUND", (1, 0), (1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.white),
        ("FONTNAME", (0, 0), (-1, -1), BOLD),
        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.insert(0, marker)
    story.insert(1, Spacer(1, 3 * mm))


def main() -> None:
    markdown = SOURCE.read_text(encoding="utf-8")
    story = parse_markdown(markdown)
    add_cover_elements(story)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    PlanDocTemplate(str(OUTPUT)).build(story)
    # Keep the previously shared download path current while MARQIVO's new
    # product filename becomes canonical.
    shutil.copyfile(OUTPUT, LEGACY_OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
