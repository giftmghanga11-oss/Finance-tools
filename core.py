import re
import pandas as pd
from openpyxl import load_workbook

MODES = ["MPESA", "CARD", "BANK", "CHQ", "ACCOUNT", "CREDIT", "CASH"]
LABEL = {"MPESA": "M-Pesa", "CARD": "Credit card", "BANK": "Bank transfer", "CHQ": "Cheques",
         "ACCOUNT": "On account", "CREDIT": "Credit sales", "CASH": "Cash"}
# POS location name -> cashbook branch name
NAME_MAP = {"ALLSOPS": "ALL SOPS", "BEE CENTER": "BEE CENTRE", "ELDORET PIONEER": "ELD PIONEER",
            "ELDORET ROMA": "ELD ROMA", "KASARANI 2": "KASARAN 2", "KIAMBU ROAD": "KIAMBU"}
# Other names a branch may write on its own cashbook -> the portal's branch name
ALIASES = {"NAKURU MAIN": "NAKURU"}
TOL = 1.0  # KES tolerance per payment mode
OVERPAY_TOL = 0.5  # KES: an invoice is flagged when its payment modes exceed the invoice total by more than this (covers POS rounding to the shilling)


def canon(name):
    """Normalise a branch name: case, spacing, POS spelling, then aliases."""
    n = " ".join(str(name).upper().split())
    n = NAME_MAP.get(n, n)
    return ALIASES.get(n, n)


def _mode(n):
    n = n.lower()
    if n.startswith("mpesa"): return "MPESA"
    if n.startswith("cc") or "card" in n: return "CARD"
    if n == "bank": return "BANK"
    if "account" in n: return "ACCOUNT"
    if n == "cash": return "CASH"
    if "cheque" in n or "chq" in n: return "CHQ"
    return "OTHER"


_PAY = re.compile(r"([A-Za-z][A-Za-z \./\-]*?):\s*(-?)Ksh([\d,\.]+)")


def _invoice_total_col(df):
    """The POS report has two 'Total' columns: the item total first, the whole-invoice total second
    (pandas names them 'Total' and 'Total.1'). The invoice total is the last one."""
    cols = [c for c in df.columns if str(c).split(".")[0].strip().lower() == "total"]
    return cols[-1] if cols else None


FLAG_COLUMNS = ["Branch", "Sale Id", "CU Invoice No.", "Invoice total", "Payment modes total", "Excess",
                "Payment modes in POS", "Counted after limiting to invoice total"]


def build_reference_checked(src):
    """Detailed POS sales report -> (ISO date, {branch: {mode: amount}}, flagged invoices DataFrame).
    Each sale is counted once. If an invoice's payment modes add up to more than the invoice total,
    only the invoice total is counted (the excess is taken off the last payment mode listed) and the
    invoice is listed in the flagged table."""
    df = pd.read_excel(src)
    dates = df["Date"].astype(str).str.extract(r"(\d{2})-(\d{2})-(\d{4})").dropna().drop_duplicates()
    if len(dates) != 1:
        raise ValueError("The POS report must contain exactly one day.")
    d, m, y = dates.iloc[0]
    sales = df.drop_duplicates("Sale Id")
    tcol = _invoice_total_col(df)
    totals = pd.to_numeric(sales[tcol], errors="coerce") if tcol else pd.Series(float("nan"), index=sales.index)
    cu = sales["CU Invoice No."] if "CU Invoice No." in sales.columns else pd.Series("", index=sales.index)
    ref, flags = {}, []
    for loc, pay, total, sid, cuno in zip(sales["Location"], sales["Payment Type"], totals, sales["Sale Id"], cu):
        b = str(loc).replace("POS ", "").strip()
        b = NAME_MAP.get(b, b)
        parts = [[name.strip(), (-1 if sign else 1) * float(amt.replace(",", ""))]  # negative = return/refund
                 for name, sign, amt in _PAY.findall(str(pay))]
        if pd.notna(total) and parts:
            s = 1 if total >= 0 else -1  # returns have a negative total: compare by size in the same direction
            paid = sum(v for _, v in parts)
            excess = s * (paid - total)
            if excess > OVERPAY_TOL:
                before = ", ".join(f"{n}: {v:,.2f}" for n, v in parts)
                remaining = excess
                for p in reversed(parts):  # take the excess off the last payment mode listed
                    if remaining <= 0:
                        break
                    if s * p[1] > 0:
                        cut = min(s * p[1], remaining)
                        p[1] = round(p[1] - s * cut, 2)
                        remaining -= cut
                flags.append({
                    "Branch": b, "Sale Id": sid, "CU Invoice No.": "" if pd.isna(cuno) else cuno,
                    "Invoice total": round(float(total), 2), "Payment modes total": round(paid, 2),
                    "Excess": round(excess, 2), "Payment modes in POS": before,
                    "Counted after limiting to invoice total": ", ".join(f"{n}: {v:,.2f}" for n, v in parts),
                })
        for name, v in parts:
            ref.setdefault(b, dict.fromkeys(MODES + ["OTHER"], 0.0))[_mode(name)] += v
    return f"{y}-{m}-{d}", ref, pd.DataFrame(flags, columns=FLAG_COLUMNS)


def build_reference(src):
    """Same as build_reference_checked but without the flagged-invoice table: (ISO date, {branch: {mode: amount}})."""
    date, ref, _ = build_reference_checked(src)
    return date, ref


KEYS = [("mpesa", "MPESA"), ("credit card", "CARD"), ("bank", "BANK"), ("cheque", "CHQ"),
        ("on account", "ACCOUNT"), ("credit sales", "CREDIT"), ("cash", "CASH")]


def find_sheet(wb, day):
    """Sheet whose name starts with the report day number, in any format (9, 09, 9TH, 9th Dec...)."""
    for ws in wb.worksheets:
        m = re.search(r"\d+", ws.title)
        if m and int(m[0]) == day:
            return ws
    raise ValueError(f"No sheet for day {day} found. Sheets in your file: {', '.join(wb.sheetnames)}")


def parse_cashbook(src, day):
    """Branch cashbook -> (sheet name, day written inside the sheet or None, branch or None, {mode: amount}).
    Picks the sheet named after the report day; reads figures by label, not position."""
    wb = load_workbook(src, data_only=True)
    ws = find_sheet(wb, day)
    out, sheet_day, branch = dict.fromkeys(MODES, 0.0), None, None
    for row in ws.iter_rows(min_row=1, max_row=40, values_only=True):
        a = str(row[0] or "").strip()
        b = str(row[1] or "").strip() if len(row) > 1 else ""
        if b.lower() == "total sales":
            break
        m = re.search(r"(\d{1,2})\s*[/\-.]\s*\d{1,2}\s*[/\-.]\s*\d{2,4}", a)
        if a.lower().startswith("date") and m:
            sheet_day = int(m[1])  # dd/mm/yyyy: only the day is compared
        if a.lower().startswith("branch name") and b:
            branch = canon(b)
        for key, mode in KEYS:
            if key in a.lower():
                num = next((c for c in row[1:] if isinstance(c, (int, float))), None)
                if num is not None: out[mode] = float(num)
                break
    return ws.title, sheet_day, branch, out


def compare(branch, ref, balances):
    """balances: list of {mode, amount}. Returns (table, errors, all_ok)."""
    bal, errs, rows = dict.fromkeys(MODES, 0.0), [], []
    for b in balances:
        bal[b["mode"]] += b["amount"]
    for m in MODES:
        pos, br = ref.get(m, 0.0), branch[m]
        gap = br - pos
        if bal[m] and (gap <= TOL or bal[m] > gap + TOL):
            errs.append(f"Balance under returns on {LABEL[m]} cannot exceed the amount your figure is above the POS ({max(gap, 0):,.2f}).")
        adj = br - bal[m]
        rows.append({"Mode": LABEL[m], "Branch": br, "Balance under returns": bal[m], "Adjusted": adj,
                     "POS": pos, "Difference": round(adj - pos, 2), "OK": abs(adj - pos) <= TOL})
    if abs(ref.get("OTHER", 0)) > TOL:
        errs.append("POS has an unrecognised payment type for this branch. Contact accounts.")
    return pd.DataFrame(rows), errs, all(r["OK"] for r in rows) and not errs


def _eat(ts):
    """Supabase timestamp (UTC) -> Nairobi time text."""
    try:
        return pd.to_datetime(ts, utc=True).tz_convert("Africa/Nairobi").strftime("%Y-%m-%d %H:%M")
    except Exception:
        return str(ts or "")


def day_report(refs, subs):
    """End-of-day report. refs: {branch: {mode: amount}} (current reference); subs: that day's submissions, oldest first.
    Uses each branch's latest submission and re-checks it against the current reference.
    Returns (summary, detail, balances) DataFrames."""
    rev = {v: k for k, v in LABEL.items()}
    last, count = {}, {}
    for s in subs:
        last[s["branch"]] = s
        count[s["branch"]] = count.get(s["branch"], 0) + 1
    summary, detail, bal = [], [], []
    for b in sorted(set(refs) | set(last)):
        s = last.get(b)
        if not s:
            summary.append({"Branch": b, "Submitted": "No", "HQ status": "Not submitted", "Matches Saify report": "-"})
            continue
        if b in refs:
            figs = {rev[r["Mode"]]: r["Branch"] for r in s["figures"]}
            tbl, _, ok = compare({m: figs.get(m, 0.0) for m in MODES}, refs[b], s["balances"] or [])
            match = "Yes" if ok else "No"
            changed = "Yes" if any(abs(refs[b].get(rev[r["Mode"]], 0.0) - r["POS"]) > TOL for r in s["figures"]) else "No"
        else:
            tbl, match, changed = pd.DataFrame(s["figures"]), "No reference", ""
        t = tbl[["Branch", "Balance under returns", "Adjusted", "POS"]].sum()
        summary.append({"Branch": b, "Submitted": "Yes", "Versions": count[b], "Last submitted": _eat(s["submitted_at"]),
                        "HQ status": s["status"], "Matches Saify report": match, "Saify report updated after Branch Submission": changed,
                        "Branch total": t["Branch"], "Balance under returns": t["Balance under returns"],
                        "Actual Total": t["Adjusted"], "Saify Actual Total": t["POS"], "Difference": round(t["Adjusted"] - t["POS"], 2),
                        "HQ note": s.get("hq_note") or ""})
        for _, r in tbl.iterrows():
            detail.append({"Branch": b, "Version": s["version"], **r.to_dict()})
        for x in s["balances"] or []:
            bal.append({"Branch": b, "Version": s["version"], "Mode": LABEL[x["mode"]], "Amount": x["amount"],
                        "Original invoice": x["original"], "Replacement invoice": x["replacement"], "Reason": x["reason"]})
    return pd.DataFrame(summary), pd.DataFrame(detail), pd.DataFrame(bal)
