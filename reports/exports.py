from io import BytesIO
from xml.sax.saxutils import escape

from django.conf import settings
from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from core.models import KindergartenInfo

XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _attachment(data, content_type, name):
    response = HttpResponse(data, content_type=content_type)
    response["Content-Disposition"] = f'attachment; filename="{name}"'
    return response


def to_excel(report, filename):
    book = Workbook()
    sheet = book.active
    sheet.title = "Hisobot"

    def append(values, bold=False):
        sheet.append(values)
        for cell in sheet[sheet.max_row]:
            if isinstance(cell.value, str):
                cell.data_type = "s"  # formula in'ektsiyasining oldini oladi
            if bold:
                cell.font = Font(bold=True)

    append([KindergartenInfo.load().name], bold=True)
    append([report.title], bold=True)
    append([])
    append(report.headers, bold=True)
    header_row = sheet.max_row
    for cell in sheet[header_row]:
        cell.fill = PatternFill("solid", fgColor="4F46E5")
        cell.font = Font(bold=True, color="FFFFFF")
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    for row in report.rows:
        append(row)
    append([])
    for label, value in report.summary:
        append([label, value], bold=True)
    for index, header in enumerate(report.headers, start=1):
        longest = max([len(str(header))] + [len(str(row[index - 1])) for row in report.rows])
        sheet.column_dimensions[get_column_letter(index)].width = min(max(longest + 3, 14), 45)
    sheet.freeze_panes = f"A{header_row + 1}"
    output = BytesIO()
    book.save(output)
    return _attachment(output.getvalue(), XLSX_TYPE, f"{filename}.xlsx")


def _register_fonts():
    if "DejaVu" not in pdfmetrics.getRegisteredFontNames():
        folder = settings.BASE_DIR / "static" / "fonts"
        pdfmetrics.registerFont(TTFont("DejaVu", folder / "DejaVuSans.ttf"))
        pdfmetrics.registerFont(TTFont("DejaVu-Bold", folder / "DejaVuSans-Bold.ttf"))


def to_pdf(report, filename):
    _register_fonts()
    output = BytesIO()
    document = SimpleDocTemplate(output, pagesize=landscape(A4), leftMargin=28, rightMargin=28,
                                 topMargin=28, bottomMargin=28, title=report.title)
    normal = ParagraphStyle("n", fontName="DejaVu", fontSize=8.5, leading=11)
    head = ParagraphStyle("h", parent=normal, fontName="DejaVu-Bold", textColor=colors.white)
    title = ParagraphStyle("t", parent=normal, fontName="DejaVu-Bold", fontSize=15, leading=20)

    def p(value, style=normal):
        return Paragraph(escape(str(value)), style)

    story = [p(KindergartenInfo.load().name), p(report.title, title), Spacer(1, 10)]
    data = [[p(h, head) for h in report.headers]]
    data += [[p(v) for v in row] for row in report.rows]
    if not report.rows:
        data.append([p("Ma'lumot yo'q")] + [p("")] * (len(report.headers) - 1))
    lengths = [
        min(max([len(str(h))] + [len(str(r[i])) for r in report.rows]), 40) + 6
        for i, h in enumerate(report.headers)
    ]
    widths = [document.width * n / sum(lengths) for n in lengths]
    table = Table(data, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4F46E5")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story += [table, Spacer(1, 10)]
    story += [p(f"{label}: {value}") for label, value in report.summary]
    document.build(story)
    return _attachment(output.getvalue(), "application/pdf", f"{filename}.pdf")
