"""Adds a SUMMARY sheet (always the last sheet) to the consolidated workbook.

Layout (matches the SUMMARY.xlsx template):
  A1 "BRANCH" | B1 "Total Paid In"
  A2.. branch names (one per branch sheet) | B2.. ='<branch>'!H6
  last row  "TOTAL" | =SUM(B2:B<last branch row>)
  E1.. branch names across, E2.. =VLOOKUP(E1,$A$2:$B$<last branch row>,2,0)
"""
from io import BytesIO

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

SUMMARY_NAME = "SUMMARY"
# Cell on each branch sheet that holds the "Total Paid In" figure.
TOTAL_CELL = "H6"
# Sheets that are not branches.
SKIP_SHEETS = {"SHEET1", SUMMARY_NAME}

# Fixed branch sequence for the SUMMARY sheet (strict order, as in the template).
BRANCH_ORDER = [
    "KASARANI",
    "JUJA",
    "RUAKA",
    "UTAWALA",
    "ROASTERS",
    "EMBU",
    "MURANGA",
    "KITENGELA",
    "KIAMBU",
    "THIKA",
    "NGONG",
    "RONGAI",
    "KERUGOYA",
    "KARATINA",
    "KAMAKIS",
    "SAIKA",
    "KENOL",
    "RUAI",
    "RUNDA",
    "GREENSPOT",
    "SYOKIMAU",
    "KIKUYU",
    "ALL SOPS",
    "NAKURU",
    "NAIVASHA",
    "MAKUPA",
    "MAKONGENI",
    "KITUI",
    "MWEA",
    "NYERI",
    "PIONEER",
    "ROMA",
    "KAKAMEGA",
    "GITHURAI",
    "MERU",
    "RIRUTA",
    "NGONG TOWN",
    "DIANI",
    "OJ",
    "RUIRU NDANI",
    "MACHAKOS",
    "KASARANI 2",
    "KITENGELA 2",
    "BEE CENTER",
    "KIAMBU TOWN",
    "GACHIE",
    "KISERIAN",
    "NAKURU TOWN",
    "MTWAPA",
    "NAROK",
    "JOGOO ROAD",
    "ZIMMERMAN",
    "OL KALOU",
    "NYAHURURU",
    "KIMBO",
    "NANYUKI",
    "THINDIGWA",
    "EMBU 2",
    "KERICHO",
    "NYAMIRA",
    "KISII",
    "BUNGOMA",
    "MIGORI",
]

_thin = Side(style="thin")
_border = Border(left=_thin, right=_thin, top=_thin, bottom=_thin)
_head_fill = PatternFill("solid", fgColor="1F4E79")
_total_fill = PatternFill("solid", fgColor="DDEBF7")


def _ref(sheet_name: str) -> str:
    """Quoted sheet reference, safe for spaces and apostrophes."""
    return "'" + sheet_name.replace("'", "''") + "'"


def add_summary_sheet(xlsx) -> bytes:
    """Take the consolidated workbook (bytes or BytesIO) and return bytes with
    a SUMMARY sheet appended as the very last sheet."""
    raw = xlsx.getvalue() if hasattr(xlsx, "getvalue") else xlsx
    wb = load_workbook(BytesIO(raw))

    # Rebuild from scratch each time so it is always current and always last.
    if SUMMARY_NAME in wb.sheetnames:
        del wb[SUMMARY_NAME]

    sheets = {n.strip().upper(): n for n in wb.sheetnames
              if n.strip().upper() not in SKIP_SHEETS}
    # Rows follow BRANCH_ORDER strictly. A listed branch with no sheet in this
    # workbook still gets its row (value 0, as in the template); any branch not
    # in the list (a brand-new one) is appended after the listed ones.
    branches = list(BRANCH_ORDER)
    extra = [n for k, n in sheets.items() if k not in set(BRANCH_ORDER)]
    branches += extra
    ws = wb.create_sheet(SUMMARY_NAME)  # create_sheet appends at the end
    wb.move_sheet(ws, offset=len(wb.sheetnames) - 1 - wb.sheetnames.index(SUMMARY_NAME))

    last = len(branches) + 1          # last branch row
    total_row = last + 1

    # Headers A1:B1
    for col, text in ((1, "BRANCH"), (2, "Total Paid In")):
        c = ws.cell(1, col, text)
        c.font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
        c.fill = _head_fill
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = _border
    ws.row_dimensions[1].height = 21.95

    # Branch rows
    for i, name in enumerate(branches, start=2):
        a = ws.cell(i, 1, name)
        a.font = Font(name="Arial", size=10)
        a.border = _border
        sheet = sheets.get(name.strip().upper())
        b = ws.cell(i, 2, f"={_ref(sheet)}!{TOTAL_CELL}" if sheet else 0)
        b.font = Font(name="Arial", size=10)
        b.number_format = "#,##0.00"
        b.alignment = Alignment(horizontal="right")
        b.border = _border

    # Total row
    a = ws.cell(total_row, 1, "TOTAL")
    b = ws.cell(total_row, 2, f"=SUM(B2:B{last})")
    for c in (a, b):
        c.font = Font(name="Arial", size=10, bold=True)
        c.fill = _total_fill
        c.border = _border
    b.number_format = "#,##0.00"
    b.alignment = Alignment(horizontal="right")

    # Horizontal block: names in row 1, lookups in row 2, from column E
    for k, name in enumerate(branches):
        col = 5 + k
        letter = get_column_letter(col)
        h = ws.cell(1, col, name)
        h.font = Font(name="Arial", size=9, bold=True)
        h.fill = _total_fill
        h.border = _border
        v = ws.cell(2, col, f"=VLOOKUP({letter}1,$A$2:$B${last},2,0)")
        v.font = Font(name="Arial", size=10)
        v.number_format = "#,##0.00"
        v.border = _border
        ws.column_dimensions[letter].width = 14

    ws.column_dimensions["A"].width = 26.7
    ws.column_dimensions["B"].width = 20.7

    out = BytesIO()
    wb.save(out)
    return out.getvalue()
