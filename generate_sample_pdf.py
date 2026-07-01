"""
generate_sample_pdf.py — builds a realistic multi-page PDF containing tables,
mixed with plain paragraph text, so the extractor can be tested against
something that isn't a trivially clean single table.
"""

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

styles = getSampleStyleSheet()

def build_pdf(path="sample_report.pdf"):
    doc = SimpleDocTemplate(path, pagesize=letter)
    elements = []

    elements.append(Paragraph("Quarterly Sales Report — Q2 2026", styles["Title"]))
    elements.append(Spacer(1, 12))
    elements.append(Paragraph(
        "This report summarizes regional sales performance for the second "
        "quarter of 2026, broken down by product line and region.",
        styles["Normal"],
    ))
    elements.append(Spacer(1, 20))

    sales_data = [
        ["Region", "Product Line", "Units Sold", "Revenue (USD)", "YoY Growth"],
        ["Northeast", "Widgets", "1,240", "62,000", "8.4%"],
        ["Northeast", "Gadgets", "890", "44,500", "3.1%"],
        ["Southeast", "Widgets", "1,510", "75,500", "12.7%"],
        ["Southeast", "Gadgets", "760", "38,000", "-1.2%"],
        ["Midwest", "Widgets", "980", "49,000", "5.6%"],
        ["Midwest", "Gadgets", "1,105", "55,250", "9.9%"],
        ["West", "Widgets", "1,890", "94,500", "15.3%"],
        ["West", "Gadgets", "1,320", "66,000", "6.8%"],
    ]
    sales_table = Table(sales_data, colWidths=[1.1*inch, 1.1*inch, 1.0*inch, 1.2*inch, 1.0*inch])
    sales_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f2f2")]),
    ]))
    elements.append(sales_table)
    elements.append(Spacer(1, 24))

    elements.append(Paragraph(
        "Employee headcount by department is shown below for context on "
        "regional staffing relative to sales volume.",
        styles["Normal"],
    ))
    elements.append(Spacer(1, 12))

    headcount_data = [
        ["Department", "Headcount", "Avg Tenure (yrs)"],
        ["Sales", "42", "3.2"],
        ["Support", "18", "2.1"],
        ["Engineering", "27", "4.5"],
        ["Marketing", "11", "2.8"],
    ]
    headcount_table = Table(headcount_data, colWidths=[2.0*inch, 1.5*inch, 1.8*inch])
    headcount_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f2f2")]),
    ]))
    elements.append(headcount_table)

    doc.build(elements)
    print(f"Sample PDF written to {path}")


if __name__ == "__main__":
    build_pdf()
