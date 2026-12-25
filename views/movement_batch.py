"""Customer Movement Batch (payment wise) -> report with live formulas.

Takes the raw POS export and rebuilds the same layout as the
"Movement batch with formulars" workbook:
  * data in A:P (K = AMOUNT, signed: PM positive, RF negative)
  * Store account  = payments where Is Debit = 0 and AMOUNT > 0
  * Sales          = (Is Debit = 1 and AMOUNT > 0) + (Is Debit = 0 and AMOUNT < 0)
  * one column per branch (T onwards) with Store account in row 2, Sales in row 3
"""
from __future__ import annotations

from io import BytesIO

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

# Branch order used in the existing report (exact Project Code as the POS prints it).
BRANCH_ORDER = [
    "POS KASARANI", "POS JUJA", "POS RUAKA", "POS UTAWALA", "POS ROASTERS", "POS EMBU",
    "POS MURANGA", "POS KITENGELA", "POS KIAMBU ROAD", "POS THIKA", "POS NGONG", "POS RONGAI",
    "POS KERUGOYA", "POS KARATINA", "POS KAMAKIS", "POS SAIKA", "POS KENOL", "POS RUAI",
    "POS RUNDA", "POS GREENSPOT", "POS SYOKIMAU", "POS KIKUYU", "POS ALLSOPS", "POS NAKURU",
    "POS NAIVASHA", "POS MAKUPA", "POS MAKONGENI", "POS KITUI", "POS MWEA", "POS NYERI",
    "POS ELDORET PIONEER", "POS ELDORET ROMA", "POS KAKAMEGA", "POS GITHURAI", "POS MERU",
    "POS RIRUTA", "POS NGONG TOWN", "POS DIANI", "POS OJ", "POS RUIRU NDANI", "POS MACHAKOS",
    "POS KASARANI 2", "POS KITENGELA 2", "POS BEE CENTER", "POS KIAMBU TOWN", "POS GACHIE",
    "POS KISERIAN", "POS NAKURU TOWN", "POS MTWAPA", "POS NAROK", "POS JOGOO ROAD",
    "POS ZIMMERMAN", "POS OL KALOU", "POS NYAHURURU", "POS KIMBO", "POS NANYUKI",
    "POS THINDIGUA", "POS EMBU 2", "POS KERICHO", "POS NYAMIRA", "POS KISII",
    "POS BUNGOMA", "POS MIGORI",
]

# Raw export column -> output column (A..P). K (AMOUNT) is a formula, not copied.
RAW_TO_OUT = [
    ("Trans Date", "A"), ("Account", "B"), ("Module", "C"), ("Trans Code", "D"),
    ("Post Dated", "E"), ("Reference", "F"), ("Description", "G"), ("Order Number", "H"),
    ("Amount Excl", "I"), ("Tax Type", "J"), ("Is Debit", "L"), ("Amount Incl", "M"),
    ("Project Code", "N"), ("Rep Code", "O"), ("GL Contra Code", "P"),
]
REQUIRED = ["Trans Date", "Trans Code", "Amount Excl", "Is Debit", "Project Code"]
# Raw header names that differ between exports
RAW_ALIASES = {"GL Contra Code": "AE"}  # raw file has the contra code under column AE (no header match needed)

REPORT_VERSION = "v3 - Sales = (L=1 and K>0) + (L=0 and K<0)"

HEADER_ROW = 2
FIRST_DATA_ROW = 3
RANGE_END = 5000          # formulas cover up to this row so pasted/extra rows are still counted
FIRST_BRANCH_COL = 20     # T


def read_movement(data: bytes, filename: str) -> pd.DataFrame:
    """Read the raw POS export (xlsx/xlsm/csv) and return a clean DataFrame."""
    if filename.lower().endswith(".csv"):
        raw = pd.read_csv(BytesIO(data), dtype=object)
    else:
        raw = pd.read_excel(BytesIO(data), dtype=object)
    raw.columns = [str(c).strip() for c in raw.columns]

    missing = [c for c in REQUIRED if c not in raw.columns]
    if missing:
        raise ValueError(
            "This doesn't look like the Customer Movement Batch export. Missing column(s): "
            + ", ".join(missing)
        )

    # The export carries the contra code in the 'GL Contra Code' column (col AE); fall back to position.
    if "GL Contra Code" not in raw.columns:
        raw["GL Contra Code"] = raw.iloc[:, 30] if raw.shape[1] > 30 else None
    for c in ("Rep Code", "Order Number", "Tax Type", "Amount Incl", "Post Dated"):
        if c not in raw.columns:
            raw[c] = None

    raw = raw.dropna(how="all")
    raw = raw[raw["Trans Code"].notna() & raw["Amount Excl"].notna()].copy()
    if raw.empty:
        raise ValueError("The movement batch has no transactions.")

    for c in ("Amount Excl", "Amount Incl", "Is Debit"):
        raw[c] = pd.to_numeric(raw[c], errors="coerce")
    raw["Is Debit"] = raw["Is Debit"].fillna(0).astype(int)
    raw["Trans Code"] = raw["Trans Code"].astype(str).str.strip().str.upper()
    raw["Project Code"] = raw["Project Code"].fillna("").astype(str).str.strip()
    raw["Description"] = raw["Description"].fillna("").astype(str).str.strip() if "Description" in raw else ""
    return raw.reset_index(drop=True)


def add_amount(df: pd.DataFrame) -> pd.DataFrame:
    """Same rule as column K: PM positive, anything else (RF) negative."""
    df = df.copy()
    df["AMOUNT"] = df["Amount Excl"].where(df["Trans Code"] == "PM", -df["Amount Excl"])
    return df


def branch_totals(df: pd.DataFrame) -> pd.DataFrame:
    """Store account and Sales per Project Code (same logic as the sheet formulas)."""
    d = add_amount(df)
    store = (d["Is Debit"] == 0) & (d["AMOUNT"] > 0)
    sales = ((d["Is Debit"] == 1) & (d["AMOUNT"] > 0)) | ((d["Is Debit"] == 0) & (d["AMOUNT"] < 0))
    d["Store account"] = d["AMOUNT"].where(store, 0.0)
    d["Sales"] = d["AMOUNT"].where(sales, 0.0)
    out = d.groupby("Project Code", dropna=False)[["Store account", "Sales"]].sum()
    codes = ordered_branches(df)
    out = out.reindex(codes).fillna(0.0)
    out.index.name = "Branch (Project Code)"
    return out.reset_index()


def ordered_branches(df: pd.DataFrame) -> list[str]:
    present = {p for p in df["Project Code"].unique()}
    codes = list(BRANCH_ORDER)
    # branches that appear in the data but are not in the standard list go at the end
    extras = sorted(p for p in present if p not in BRANCH_ORDER)
    return codes + extras


def build_movement_workbook(df: pd.DataFrame) -> tuple[bytes, list[str]]:
    """Build the report. Returns (xlsx bytes, branches found in data but not in the standard list)."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Sheet1"

    n = len(df)
    last = FIRST_DATA_ROW + n - 1
    R = RANGE_END

    # ---- headers (row 2) ----
    headers = {"A": "Trans Date", "B": "Account", "C": "Module", "D": "Trans Code",
               "E": "Post Dated", "F": "Reference", "G": "Description", "H": "Order Number",
               "I": "Amount Excl", "J": "Tax Type", "K": "AMOUNT", "L": "Is Debit",
               "M": "Amount Incl", "N": "Project Code", "O": "Rep Code", "P": "GL Contra Code",
               "Q": "Store acct amt", "R": "Sales amt"}
    bold = Font(bold=True)
    head_fill = PatternFill("solid", fgColor="D9D9D9")
    for col, text in headers.items():
        c = ws[f"{col}{HEADER_ROW}"]
        c.value = text
        c.font = bold
        c.fill = head_fill
    ws["K2"].fill = PatternFill("solid", fgColor="FFFF00")

    # ---- data ----
    col_of = dict(RAW_TO_OUT)
    for i, rec in enumerate(df.to_dict("records")):
        r = FIRST_DATA_ROW + i
        for raw_name, col in RAW_TO_OUT:
            v = rec.get(raw_name)
            if pd.isna(v) if not isinstance(v, (list, dict)) else False:
                v = None
            ws[f"{col}{r}"] = v
        ws[f"K{r}"] = f'=IF(D{r}="PM",I{r},-I{r})'
        # helper columns: SUBTOTAL(109) returns 0 for filtered-out rows, so filters still work
        ws[f"Q{r}"] = f"=IF(AND(L{r}=0,K{r}>0),SUBTOTAL(109,K{r}),0)"
        ws[f"R{r}"] = f"=IF(OR(AND(L{r}=1,K{r}>0),AND(L{r}=0,K{r}<0)),SUBTOTAL(109,K{r}),0)"

    # ---- row 1 totals (same cells as the existing report) ----
    ws["K1"] = "Store account"
    ws["L1"] = f"=SUM($Q${FIRST_DATA_ROW}:$Q${R})"
    ws["L1"].fill = PatternFill("solid", fgColor="FFC000")
    ws["N1"] = "sales"
    ws["O1"] = f"=SUM($R${FIRST_DATA_ROW}:$R${R})"
    ws["O1"].fill = PatternFill("solid", fgColor="00B050")

    # ---- per-branch block ----
    branches = ordered_branches(df)
    extras = [b for b in branches if b not in BRANCH_ORDER]
    ws["S1"] = REPORT_VERSION[:2]
    ws["S2"] = "store account"
    ws["S3"] = "Sales"
    grey = PatternFill("solid", fgColor="B7B7B7")
    for j, code in enumerate(branches):
        col = get_column_letter(FIRST_BRANCH_COL + j)
        h = ws[f"{col}1"]
        h.value = code
        h.font = bold
        h.fill = grey
        h.alignment = Alignment(horizontal="center", wrap_text=True)
        ws[f"{col}2"] = f"=SUMIFS($Q${FIRST_DATA_ROW}:$Q${R},$N${FIRST_DATA_ROW}:$N${R},{col}$1)"
        ws[f"{col}3"] = f"=SUMIFS($R${FIRST_DATA_ROW}:$R${R},$N${FIRST_DATA_ROW}:$N${R},{col}$1)"
        ws[f"{col}2"].number_format = ws[f"{col}3"].number_format = "#,##0.00"
        ws.column_dimensions[col].width = 14

    first = get_column_letter(FIRST_BRANCH_COL)
    lastc = get_column_letter(FIRST_BRANCH_COL + len(branches) - 1)
    tot = get_column_letter(FIRST_BRANCH_COL + len(branches))
    chk = get_column_letter(FIRST_BRANCH_COL + len(branches) + 1)
    ws[f"{tot}1"] = "TOTAL"
    ws[f"{tot}1"].font = bold
    ws[f"{tot}1"].fill = grey
    ws[f"{tot}2"] = f"=SUM({first}2:{lastc}2)"
    ws[f"{tot}3"] = f"=SUM({first}3:{lastc}3)"
    ws[f"{chk}1"] = "CHECK (should be 0)"
    ws[f"{chk}1"].font = bold
    ws[f"{chk}1"].fill = grey
    ws[f"{chk}2"] = f"=ROUND($L$1-{tot}2,2)"
    ws[f"{chk}3"] = f"=ROUND($O$1-{tot}3,2)"
    for c in (tot, chk):
        for r in (2, 3):
            ws[f"{c}{r}"].number_format = "#,##0.00"
        ws.column_dimensions[c].width = 16

    # ---- formats ----
    for r in range(FIRST_DATA_ROW, last + 1):
        for col in "IKMQR":
            ws[f"{col}{r}"].number_format = "#,##0.00"
    for ref in ("L1", "O1"):
        ws[ref].number_format = "#,##0.00"
        ws[ref].font = bold
    widths = {"A": 12, "B": 12, "C": 8, "D": 10, "E": 10, "F": 15, "G": 30, "H": 15, "I": 13,
              "J": 9, "K": 15, "L": 13, "M": 13, "N": 20, "O": 10, "P": 12, "Q": 14, "R": 14, "S": 14}
    for col, w in widths.items():
        ws.column_dimensions[col].width = w
    ws.row_dimensions[1].height = 32
    ws.freeze_panes = "A3"
    ws.auto_filter.ref = f"A{HEADER_ROW}:R{last}"
    wb.calculation.fullCalcOnLoad = True

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue(), extras


def movement_output_name(df: pd.DataFrame) -> str:
    try:
        d = str(df["Trans Date"].dropna().iloc[0]).replace("/", "-")
    except Exception:
        d = ""
    return f"Customer Movement Batch - {d}.xlsx" if d else "Customer Movement Batch.xlsx"
