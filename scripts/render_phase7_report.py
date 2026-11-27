"""Renderiza el informe Markdown de Fase 7 como PDF legible y reproducible."""
from __future__ import annotations

import html
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "ANEMIA_V2_INFORME_FINAL.md"
OUTPUT = ROOT / "docs" / "ANEMIA_V2_INFORME_FINAL.pdf"


def inline(value: str) -> str:
    value = html.escape(value)
    value = re.sub(r"\[([^]]+)\]\((https?://[^)]+)\)",
                   r'<link href="\2" color="#0c6b83">\1</link>', value)
    value = re.sub(r"\[([^]]+)\]\(([^)]+)\)", r"\1", value)
    value = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", value)
    value = re.sub(r"`([^`]+)`", r"<font color='#0c6b83'>\1</font>", value)
    return value


def main() -> None:
    regular = Path("C:/Windows/Fonts/arial.ttf")
    bold = Path("C:/Windows/Fonts/arialbd.ttf")
    if regular.exists() and bold.exists():
        pdfmetrics.registerFont(TTFont("Arial", str(regular)))
        pdfmetrics.registerFont(TTFont("Arial-Bold", str(bold)))
        pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold")
        font = "Arial"
    else:
        font = "Helvetica"
    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle("Title7", parent=base["Title"], fontName=font,
                                fontSize=18, leading=22, textColor=colors.HexColor("#123b54"),
                                spaceAfter=12),
        "h2": ParagraphStyle("H27", parent=base["Heading2"], fontName=font,
                             fontSize=12, leading=15, textColor=colors.HexColor("#123b54"),
                             spaceBefore=13, spaceAfter=7),
        "h3": ParagraphStyle("H37", parent=base["Heading3"], fontName=font,
                             fontSize=10, leading=13, textColor=colors.HexColor("#123b54"),
                             spaceBefore=10, spaceAfter=5),
        "body": ParagraphStyle("Body7", parent=base["BodyText"], fontName=font,
                               fontSize=9, leading=13, spaceAfter=7),
        "bullet": ParagraphStyle("Bullet7", parent=base["BodyText"], fontName=font,
                                 fontSize=9, leading=13, leftIndent=14, firstLineIndent=-9,
                                 spaceAfter=4),
        "cell": ParagraphStyle("Cell7", parent=base["BodyText"], fontName=font,
                               fontSize=8, leading=11, alignment=TA_CENTER),
    }
    story = []
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if line.startswith("| "):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r"[:\-]+", c) for c in cells):
                    rows.append([Paragraph(inline(c), styles["cell"]) for c in cells])
                i += 1
            table = Table(rows, repeatRows=1, hAlign="LEFT",
                          colWidths=[5.2*cm, 3.1*cm, 3.5*cm, 3*cm])
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8f2f5")),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#c5d4dc")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]))
            story.append(table)
            story.append(Spacer(1, 7))
            continue
        if line.startswith("# "):
            story.append(Paragraph(inline(line[2:]), styles["title"]))
            story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#19a5a6")))
            story.append(Spacer(1, 10))
        elif line.startswith("## "):
            story.append(Paragraph(inline(line[3:]), styles["h2"]))
        elif line.startswith("### "):
            story.append(Paragraph(inline(line[4:]), styles["h3"]))
        elif line.startswith("- "):
            story.append(Paragraph("• " + inline(line[2:]), styles["bullet"]))
        elif re.match(r"^\d+\. ", line):
            story.append(Paragraph(inline(line), styles["body"]))
        else:
            story.append(Paragraph(inline(line), styles["body"]))
        i += 1

    doc = SimpleDocTemplate(str(OUTPUT), pagesize=A4,
                            leftMargin=2.0*cm, rightMargin=2.0*cm,
                            topMargin=1.8*cm, bottomMargin=1.8*cm,
                            title="AnemIA v2 - Informe técnico de Sistemas Distribuidos",
                            author="Grupo 07 - proyecto académico")

    def page(canvas, document):
        canvas.setFont(font, 8)
        canvas.setFillColor(colors.HexColor("#607783"))
        canvas.drawString(2*cm, 1.1*cm, "AnemIA v2 · Sistemas Distribuidos · 2026")
        canvas.drawRightString(A4[0]-2*cm, 1.1*cm, str(document.page))

    doc.build(story, onFirstPage=page, onLaterPages=page)
    print(OUTPUT)


if __name__ == "__main__":
    main()
