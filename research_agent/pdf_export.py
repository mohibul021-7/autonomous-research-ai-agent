
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    PageBreak,
)


def build_report_pdf(result):
    """Generate a downloadable PDF from a research result."""

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
    )

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="ReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=20,
        spaceAfter=20,
    ))

    styles.add(ParagraphStyle(
        name="SectionHeading",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#174A73"),
        spaceBefore=14,
        spaceAfter=8,
    ))

    story = []

    def add_paragraph(text, style="BodyText"):
        safe_text = escape(str(text))
        story.append(Paragraph(safe_text, styles[style]))
        story.append(Spacer(1, 8))

    report = result["report"]
    sources = result.get("sources", [])

    # Title
    add_paragraph(report.title, "ReportTitle")

    add_paragraph("Research Topic", "SectionHeading")
    add_paragraph(result["topic"])

    # Executive Summary
    add_paragraph("Executive Summary", "SectionHeading")
    add_paragraph(report.executive_summary)

    # Key Findings
    add_paragraph("Key Findings", "SectionHeading")

    for index, finding in enumerate(report.key_findings, start=1):
        add_paragraph(f"{index}. {finding.heading}", "Heading3")
        add_paragraph(finding.explanation)
        add_paragraph(
            "Supporting Sources: "
            + ", ".join(finding.source_ids)
        )

    # Conclusion
    add_paragraph("Conclusion", "SectionHeading")
    add_paragraph(report.conclusion)

    # Limitations
    add_paragraph("Research Limitations", "SectionHeading")

    for limitation in report.limitations:
        add_paragraph("• " + limitation)

    # References
    story.append(PageBreak())
    add_paragraph("Research References", "SectionHeading")

    for source in sources:
        source_id = source.get("id", "N/A")
        title = source.get("title", "Untitled")
        url = source.get("url", "")

        add_paragraph(f"{source_id}: {title}")
        if url:
            add_paragraph(url)

    document.build(story)

    pdf_data = buffer.getvalue()
    buffer.close()

    return pdf_data
