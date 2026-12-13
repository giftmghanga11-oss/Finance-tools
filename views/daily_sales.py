import base64
import datetime as dt
from email.message import EmailMessage
from email.utils import formataddr
import io
from pathlib import Path
import random
import re
import smtplib
from urllib.parse import quote

from openpyxl.styles import Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components
import core

ROOT = Path(__file__).resolve().parent.parent

DETAIL_BRANCH_SEQUENCE = [
    "KASARANI", "JUJA", "RUAKA", "UTAWALA", "ROASTERS", "EMBU", "MURANGA",
    "KITENGELA", "KIAMBU", "THIKA", "NGONG", "RONGAI", "KERUGOYA", "KARATINA",
    "KAMAKIS", "SAIKA", "KENOL", "RUAI", "RUNDA", "GREENSPOT", "SYOKIMAU",
    "KIKUYU", "ALL SOPS", "NAKURU", "NAIVASHA", "MAKUPA", "MAKONGENI", "KITUI",
    "MWEA", "NYERI", "ELD PIONEER", "ELD ROMA", "KAKAMEGA", "GITHURAI", "MERU",
    "RIRUTA", "NGONG TOWN", "DIANI", "OJ", "RUIRU NDANI", "MACHAKOS",
    "KASARAN 2", "KITENGELA 2", "BEE CENTRE", "KIAMBU TOWN", "GACHIE",
    "KISERIAN", "NAKURU TOWN", "MTWAPA", "NAROK", "JOGOO ROAD", "ZIMMERMAN",
    "OL KALOU", "NYAHURURU", "KIMBO", "NANYUKI", "THINDIGUA", "EMBU 2",
    "KERICHO", "NYAMIRA", "KISII", "BUNGOMA", "MIGORI",
]

DETAIL_MODE_ROWS = [
    ("MPESA SALES", ("mpesa", "mpesa sales", "m-pesa", "m-pesa sales")),
    ("CREDIT CARD SALES", ("card", "credit card", "credit card sales", "pdq", "visa")),
    ("BANK TRANFER SALES", ("bank", "bank transfer", "bank tranfer", "bank transfer sales", "bank tranfer sales", "eft", "rtgs")),
    ("CHQ RECEIPTS SALES", ("cheque", "chq", "chq receipts", "chq receipts sales", "cheque receipts")),
    ("ON ACCOUNT SALES", ("on account", "on_account", "on account sales")),
    ("CREDIT SALES", ("credit", "credit sales")),
    ("CASH SALES", ("cash", "cash sales")),
]

st.html(
    "<style>[data-testid='stElementContainer']:has(iframe[height='0']) "
    "{height: 0; min-height: 0; margin: 0; overflow: hidden;}</style>"
)
if not hasattr(core, "day_report"):
    st.error("core.py in the root folder is out of date. Replace it with the newest core.py and restart.")
    st.stop()


def S(key, default=None):
    try:
        return st.secrets.get(key, default)
    except Exception:
        return default


try:
    list(st.secrets.keys())  # forces the file to load so a typo in it is reported, not hidden
except FileNotFoundError:
    pass
except Exception as e:
    st.error(f"Your secrets.toml has a mistake and could not be read: {e}")
    st.stop()

URL, KEY = (S("supabase_url") or "").rstrip("/"), S("supabase_key") or ""
if not URL or not KEY:
    st.error("Add supabase_url and supabase_key to .streamlit/secrets.toml (or Streamlit Cloud Secrets), then restart.")
    st.stop()

HDR = {"apikey": KEY}
if KEY.startswith("eyJ"):  # legacy JWT keys also need the Authorization header; sb_secret_ keys do not
    HDR["Authorization"] = f"Bearer {KEY}"


def rest(method, table, params=None, body=None, prefer=None):
    h = {**HDR, "Content-Type": "application/json"}
    if prefer:
        h["Prefer"] = prefer
    r = requests.request(method, f"{URL}/rest/v1/{table}", headers=h, params=params, json=body, timeout=30)
    if not r.ok:
        raise RuntimeError(f"Supabase error {r.status_code}: {r.text[:300]}")
    return r.json() if r.text else []


@st.cache_data(ttl=60)
def get_hq_password():
    rows = rest("GET", "app_config", {"select": "value", "key": "eq.hq_password", "limit": "1"})
    return rows[0]["value"] if rows else ""


def put_file(path, data):
    r = requests.post(
        f"{URL}/storage/v1/object/reports/{quote(path)}",
        data=data,
        timeout=60,
        headers={**HDR, "Content-Type": "application/octet-stream", "x-upsert": "true"},
    )
    if not r.ok:
        raise RuntimeError(f"File upload failed {r.status_code}: {r.text[:300]}")


def get_file(path):
    r = requests.get(f"{URL}/storage/v1/object/reports/{quote(path)}", headers=HDR, timeout=60)
    r.raise_for_status()
    return r.content


def delete_files(paths):
    clean = [p for p in paths if p]
    if not clean:
        return
    try:
        requests.delete(
            f"{URL}/storage/v1/object/reports",
            headers={**HDR, "Content-Type": "application/json"},
            json={"prefixes": clean},
            timeout=30,
        )
    except Exception:
        pass


def safe(name):
    return re.sub(r"[^A-Za-z0-9._-]", "_", name)


def send_mail(to, subject, body, files=(), reply_to=None, cc=None, sender_name=None):
    if not S("smtp_host"):
        return False, "Email is not configured (add smtp_* secrets)."
    try:
        msg = EmailMessage()
        msg["From"], msg["Subject"] = formataddr((sender_name or "", S("smtp_user"))), subject
        msg["To"] = to if isinstance(to, str) else ", ".join(to)
        if cc:
            msg["Cc"] = cc
        if reply_to:
            msg["Reply-To"] = reply_to
        msg.set_content(body)
        for name, data in files:
            msg.add_attachment(data, maintype="application", subtype="octet-stream", filename=name)
        port = int(S("smtp_port", 465))
        with (smtplib.SMTP_SSL(S("smtp_host"), port, timeout=30) if port == 465 else smtplib.SMTP(S("smtp_host"), port, timeout=30)) as s:
            if port != 465:
                s.starttls()  # port 587 (Microsoft 365, many company mailboxes)
            s.login(S("smtp_user"), S("smtp_password"))
            s.send_message(msg)
        return True, ""
    except Exception as e:
        return False, f"Email failed: {e}"


SOUNDS = ROOT / "sounds"


@st.cache_data
def sound(kind):
    """sounds/error.mp3 for a mismatch; sounds/success.mp3 for a match and for a submitted report."""
    f = SOUNDS / ("error.mp3" if kind == "error" else "success.mp3")
    return f.read_bytes() if f.exists() else None


def play(kind):
    data = sound(kind)
    if not data:
        return
    b64 = base64.b64encode(data).decode()
    components.html(
        f"<script>new Audio('data:audio/mpeg;base64,{b64}').play().catch(function(){{}});</script>",
        height=0,
    )


def build_eml(to, subject, body, files):
    """An unsent email draft (.eml) with the files attached; Outlook opens it ready to send."""
    m = EmailMessage()
    m["To"], m["Subject"], m["X-Unsent"] = ", ".join(to), subject, "1"
    m.set_content(body)
    for name, data in files:
        m.add_attachment(data, maintype="application", subtype="octet-stream", filename=name)
    return m.as_bytes()


def show_draft(branch, date):
    """Step 3 notification: the report is saved and submitted; then the email to accounts."""
    d = st.session_state.get("draft")
    if not d or d["key"] != (branch, date):
        return
    st.success(f"Report verified and saved (version {d['v']}) and submitted successfully.")
    st.info(
        "Your report is saved and visible to HQ. Now send the email below "
        "so accounts also receive the two files by mail."
    )
    kw = dict(file_name=safe(f"{branch}_{date}_v{d['v']}") + ".eml", mime="message/rfc822")
    try:
        st.download_button("1. Download the email (files already attached)", d["eml"], on_click="ignore", **kw)
    except TypeError:
        st.download_button("1. Download the email (files already attached)", d["eml"], **kw)
    st.caption("2. Open the downloaded file. Outlook shows a ready email with both files attached. Check it and click Send.")
    to = ",".join(d["to"])
    qs = f"subject={quote(d['subject'])}&body={quote(d['body'])}"
    with st.expander("Outlook did not open it? Use a link instead (you attach the files yourself)"):
        st.link_button("Open my mailbox", f"mailto:{to}?{qs}")
        st.link_button("Open Outlook on the web", f"https://outlook.office.com/mail/deeplink/compose?to={quote(to)}&{qs}")
        st.warning("Attach: " + " and ".join(d["names"]))


def _extract_mode_amounts(figures_records):
    """Map a submission's figures list into the 7 standard Detail by mode rows."""
    out = {row_label: 0.0 for row_label, _ in DETAIL_MODE_ROWS}
    if not figures_records:
        return out

    alias_to_row = {}
    for row_label, aliases in DETAIL_MODE_ROWS:
        alias_to_row[row_label.lower()] = row_label
        for a in aliases:
            alias_to_row[a.lower()] = row_label
    for code, lbl in getattr(core, "LABEL", {}).items():
        if lbl.lower() in alias_to_row:
            alias_to_row[str(code).lower()] = alias_to_row[lbl.lower()]

    for rec in figures_records:
        raw_mode = str(rec.get("Mode", "")).strip().lower()
        target = alias_to_row.get(raw_mode)
        if not target:
            for alias, row_label in alias_to_row.items():
                if alias and (alias in raw_mode or raw_mode in alias):
                    target = row_label
                    break
        if not target:
            continue

        val = None
        for col in ("Cashbook", "Submitted", "Branch", "Actual", "Amount", "Value"):
            if col in rec and rec[col] is not None and pd.notna(rec[col]):
                val = rec[col]
                break
        if val is None:
            for k, v in rec.items():
                if k not in ("Mode", "OK", "POS", "Saify", "Reference", "Difference", "Variance") and isinstance(v, (int, float)) and pd.notna(v):
                    val = v
                    break
        if val is not None:
            try:
                out[target] += float(val)
            except (TypeError, ValueError):
                pass
    return out


def _write_detail_by_mode_sheet(ws, day_str, summary, subs):
    """Build the 'Detail by mode' sheet matching the exact template layout, branch order, date, and latest version."""
    thin = Side(style="thin", color="000000")
    grid_border = Border(top=thin, bottom=thin, left=thin, right=thin)

    header_font = Font(name="Arial", size=10, bold=True, color="000000")
    header_fill = PatternFill(start_color="DAE9F8", end_color="DAE9F8", fill_type="solid")

    mode_label_font = Font(name="Arial", size=10, bold=True, color="000000")
    data_font = Font(name="Calibri", size=11, bold=False, color="000000")

    total_font = Font(name="Arial", size=10, bold=True, color="000000")
    total_fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")

    meta_label_font = Font(name="Calibri", size=11, bold=True)
    version_font = Font(name="Arial", size=10, bold=False, color="000000")

    latest_sub = {}
    for s in subs:
        b = str(s.get("branch", "")).strip().upper()
        if b:
            latest_sub[b] = s

    summary_by_branch = {}
    if not summary.empty and "Branch" in summary.columns:
        for _, r in summary.iterrows():
            b = str(r.get("Branch", "")).strip().upper()
            if b:
                summary_by_branch[b] = r

    branches = list(DETAIL_BRANCH_SEQUENCE)
    seen = set(branches)
    for b in list(summary_by_branch.keys()) + list(latest_sub.keys()):
        if b and b not in seen:
            branches.append(b)
            seen.add(b)

    ws.cell(1, 1, "Date").font = Font(name="Calibri", size=11, bold=False)
    date_cell = ws.cell(1, 2, dt.date.fromisoformat(day_str))
    date_cell.font = Font(name="Calibri", size=11, bold=False)
    date_cell.number_format = "mm-dd-yy"

    c_hdr = ws.cell(2, 1, "BRANCH NAME")
    c_hdr.font = header_font
    c_hdr.fill = header_fill
    c_hdr.border = grid_border

    for idx, b in enumerate(branches, start=2):
        cell = ws.cell(2, idx, b)
        cell.font = header_font
        cell.fill = header_fill
        cell.border = grid_border

    total_col = len(branches) + 2
    c_tot_hdr = ws.cell(2, total_col, "TOTAL")
    c_tot_hdr.font = header_font
    c_tot_hdr.fill = header_fill
    c_tot_hdr.border = grid_border

    branch_modes = {}
    for b in branches:
        s = latest_sub.get(b)
        branch_modes[b] = _extract_mode_amounts(s.get("figures") if s else None)

    last_branch_letter = get_column_letter(total_col - 1)

    for offset, (row_label, _) in enumerate(DETAIL_MODE_ROWS):
        r = 3 + offset
        lbl_cell = ws.cell(r, 1, row_label)
        lbl_cell.font = mode_label_font
        lbl_cell.border = grid_border

        for idx, b in enumerate(branches, start=2):
            val = branch_modes[b][row_label]
            val = int(val) if float(val).is_integer() else round(val, 2)
            cell = ws.cell(r, idx, val)
            cell.font = data_font
            cell.border = grid_border

        tot_cell = ws.cell(r, total_col, f"=SUM(B{r}:{last_branch_letter}{r})")
        tot_cell.font = data_font
        tot_cell.border = grid_border

    tot_lbl = ws.cell(10, 1, "TOTAL SALES")
    tot_lbl.font = total_font
    tot_lbl.fill = total_fill
    tot_lbl.border = grid_border

    for idx in range(2, total_col + 1):
        col_letter = get_column_letter(idx)
        cell = ws.cell(10, idx, f"=SUM({col_letter}3:{col_letter}9)")
        cell.font = total_font
        cell.fill = total_fill
        cell.border = grid_border

    ver_lbl = ws.cell(11, 1, "Version")
    ver_lbl.font = meta_label_font

    match_lbl = ws.cell(12, 1, "Report Match")
    match_lbl.font = meta_label_font

    for idx, b in enumerate(branches, start=2):
        s = latest_sub.get(b)
        srow = summary_by_branch.get(b)

        ver_val = None
        if s and s.get("version") is not None:
            ver_val = int(s["version"])
        elif srow is not None and pd.notna(srow.get("Versions")):
            try:
                ver_val = int(srow["Versions"])
            except (TypeError, ValueError):
                ver_val = None

        v_cell = ws.cell(11, idx, ver_val)
        v_cell.font = version_font

        match_val = None
        if srow is not None:
            m_str = str(srow.get("Matches Saify report", "")).strip().lower()
            if m_str == "yes":
                match_val = True
            elif m_str == "no":
                match_val = False
        elif s is not None:
            figs = s.get("figures") or []
            if figs and any("OK" in f for f in figs):
                match_val = all(bool(f.get("OK")) for f in figs if "OK" in f)

        m_cell = ws.cell(12, idx, match_val)
        m_cell.font = data_font


def day_report_ui():
    latest = rest("GET", "ref", {"select": "date", "order": "date.desc", "limit": "1"})
    default = dt.date.fromisoformat(latest[0]["date"]) if latest else dt.date.today()
    day = str(st.date_input("Report date (any past day)", value=default))
    refs = {r["branch"]: r["data"] for r in rest("GET", "ref", {"select": "branch,data", "date": f"eq.{day}"})}
    subs = rest("GET", "subs", {"select": "*", "date": f"eq.{day}", "order": "id"})
    if not refs and not subs:
        st.info(f"No report saved for {day}. Pick another date.")
        return
    if refs and not subs:
        st.warning(f"The POS reference for {day} is saved, but no branch has submitted a report for it yet.")
    if not refs:
        st.warning("No POS reference was uploaded for this date, so submissions cannot be re-checked.")

    summary, detail, bal = core.day_report(refs, subs)
    sub_n = int((summary["Submitted"] == "Yes").sum())
    c = st.columns(5)
    c[0].metric("Branches", len(summary))
    c[1].metric("Submitted", sub_n)
    c[2].metric("Not submitted", len(summary) - sub_n)
    c[3].metric("Confirmed", int((summary["HQ status"] == "Confirmed").sum()))
    c[4].metric("Not matching Saify report", int((summary["Matches Saify report"] == "No").sum()))

    st.dataframe(summary, hide_index=True)

    unsubmitted_fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
    unsubmitted_font = Font(color="9C0006")

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        summary.to_excel(w, sheet_name="Summary", index=False)
        ws_sum = w.sheets["Summary"]
        if "Submitted" in summary.columns:
            sub_col_idx = summary.columns.get_loc("Submitted") + 1
            for row_idx in range(2, len(summary) + 2):
                val = str(ws_sum.cell(row=row_idx, column=sub_col_idx).value or "").strip().lower()
                if val == "no":
                    for col_idx in range(1, len(summary.columns) + 1):
                        cell = ws_sum.cell(row=row_idx, column=col_idx)
                        cell.fill = unsubmitted_fill
                        cell.font = unsubmitted_font

        ws_det = w.book.create_sheet(title="Detail by mode")
        _write_detail_by_mode_sheet(ws_det, day, summary, subs)

        if not bal.empty:
            bal.to_excel(w, sheet_name="Balance under returns", index=False)

        for ws in w.book.worksheets:
            for col in ws.columns:
                col_letter = col[0].column_letter
                max_len = 0
                for cell in col:
                    v = str(cell.value or "")
                    if v.startswith("="):
                        v = "123,456,789"
                    max_len = max(max_len, len(v))
                ws.column_dimensions[col_letter].width = min(40, max(12, max_len + 2))

    kw = dict(file_name=f"Daily_report_{day}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    try:
        st.download_button("Download Excel report", buf.getvalue(), on_click="ignore", **kw)
    except TypeError:
        st.download_button("Download Excel report", buf.getvalue(), **kw)
    st.caption(
        "Each branch's latest submission is shown and re-checked against the current POS reference. "
        "All submissions and files are kept permanently."
    )


def workbooks_archive_ui():
    """Allow any HQ user to select any date, branch, and version to download saved workbooks/cashbooks."""
    rows = rest(
        "GET",
        "subs",
        {
            "select": "id,branch,date,version,status,submitted_at,wb_name,workbook_path,cb_name,cashbook_path",
            "order": "date.desc,id.desc",
            "limit": "2000",
        },
    )
    if not rows:
        st.info("No branch workbooks have been uploaded yet.")
        return

    dates = sorted({r["date"] for r in rows if r.get("date")}, reverse=True)
    c1, c2, c3 = st.columns(3)
    sel_date = c1.selectbox("Report date", dates)

    day_rows = [r for r in rows if r.get("date") == sel_date]
    branches = sorted({r["branch"] for r in day_rows if r.get("branch")})
    sel_branch = c2.selectbox("Branch", branches)

    branch_rows = sorted(
        [r for r in day_rows if r.get("branch") == sel_branch],
        key=lambda x: int(x.get("version") or 0),
        reverse=True,
    )
    version_labels = {
        f"v{r['version']} — {r.get('status', '')} ({str(r.get('submitted_at') or '')[:16]})": r
        for r in branch_rows
    }
    sel_ver_label = c3.selectbox("Version", list(version_labels.keys()))
    chosen = version_labels[sel_ver_label]

    st.caption(f"All uploads for **{sel_branch}** on **{sel_date}**:")
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "ID": r["id"],
                    "Version": r["version"],
                    "Status": r.get("status"),
                    "Submitted at": str(r.get("submitted_at") or "")[:19],
                    "Workbook": r.get("wb_name"),
                    "Cashbook": r.get("cb_name"),
                }
                for r in branch_rows
            ]
        ),
        hide_index=True,
    )

    col_wb, col_cb = st.columns(2)
    if chosen.get("workbook_path") and chosen.get("wb_name"):
        wb_bytes = get_file(chosen["workbook_path"])
        col_wb.download_button(
            f"Download Workbook ({chosen['wb_name']})",
            wb_bytes,
            file_name=chosen["wb_name"],
            key=f"arch_wb_{chosen['id']}",
        )
    else:
        col_wb.warning("No workbook file path recorded for this submission.")

    if chosen.get("cashbook_path") and chosen.get("cb_name"):
        cb_bytes = get_file(chosen["cashbook_path"])
        col_cb.download_button(
            f"Download Cashbook ({chosen['cb_name']})",
            cb_bytes,
            file_name=chosen["cb_name"],
            key=f"arch_cb_{chosen['id']}",
        )


def save_draft(branch, date, cb_name, cb_bytes, wb_name, wb_bytes, table, balances, ok):
    """Keep what a branch has attached (not yet submitted) so HQ can see it. Never blocks the branch."""
    try:
        base = f"drafts/{safe(branch)}/{date}"
        cb_path = f"{base}/cashbook_{safe(cb_name)}"
        put_file(cb_path, cb_bytes)
        wb_path = None
        if wb_name and wb_bytes is not None:
            wb_path = f"{base}/workbook_{safe(wb_name)}"
            put_file(wb_path, wb_bytes)
        rest(
            "POST",
            "drafts",
            {"on_conflict": "branch,date"},
            [{
                "branch": branch, "date": date, "cb_name": cb_name, "cashbook_path": cb_path,
                "wb_name": wb_name, "workbook_path": wb_path,
                "figures": table.to_dict("records"), "balances": balances, "matches": bool(ok),
                "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }],
            "resolution=merge-duplicates",
        )
    except Exception:
        pass


def remove_draft(branch, date, draft_row=None):
    """Delete an unsubmitted draft record and any stored draft files for a branch & date."""
    if draft_row:
        delete_files([draft_row.get("cashbook_path"), draft_row.get("workbook_path")])
    rest("DELETE", "drafts", {"branch": f"eq.{branch}", "date": f"eq.{date}"})


def _finalize_branch_submission(branch, date, cb_name, cb_bytes, wb_name, wb_bytes, table, balances, sig):
    """Persist files & submission row to Supabase, clear draft, and prepare email/draft notification."""
    old = rest("GET", "subs", {"select": "version", "branch": f"eq.{branch}", "date": f"eq.{date}"})
    v = max([o["version"] for o in old], default=0) + 1
    base = f"{safe(branch)}/{date}/v{v}"
    cb_path = f"{base}_cashbook_{safe(cb_name)}"
    wb_path = f"{base}_workbook_{safe(wb_name)}"
    put_file(cb_path, cb_bytes)
    put_file(wb_path, wb_bytes)
    rest(
        "POST",
        "subs",
        body={
            "branch": branch,
            "date": date,
            "version": v,
            "status": "Submitted",
            "cashbook_path": cb_path,
            "cb_name": cb_name,
            "workbook_path": wb_path,
            "wb_name": wb_name,
            "figures": table.to_dict("records"),
            "balances": balances,
        },
    )
    st.session_state["submitted_sig"] = sig
    try:
        rest("DELETE", "drafts", {"branch": f"eq.{branch}", "date": f"eq.{date}"})
    except RuntimeError:
        pass
    subject = f"{branch} - {date} - Version {v}" + (" - ADJUSTED" if balances else "")
    body = "Please find attached today's sales report."
    if balances:
        body += f"\n\nBalance under returns is Ksh {sum(b['amount'] for b in balances):,.2f}"
    to = list(S("accounts_emails", []))
    files = [(cb_name, cb_bytes), (wb_name, wb_bytes)]
    if not to:
        st.error("accounts_emails is missing in secrets.toml, so the To address is empty.")
    if S("email_mode", "mailbox") == "portal":  # optional: portal sends by SMTP itself
        bem = (rest("GET", "branches", {"select": "email", "branch": f"eq.{branch}"}) or [{}])[0].get("email") or None
        sent, msg = send_mail(to, subject, body, files, reply_to=bem, cc=bem, sender_name=f"{branch} (Report Portal)")
        st.success(f"Report verified and saved (version {v}) and submitted successfully. " + ("Accounts notified by email." if sent else ""))
        if not sent:
            st.warning(msg)
    else:  # default: a ready-to-send draft for the cashier's own Outlook
        st.session_state["draft"] = {
            "key": (branch, date),
            "v": v,
            "subject": subject,
            "body": body,
            "to": to,
            "eml": build_eml(to, subject, body, files),
            "names": [cb_name, wb_name],
        }
    play("success")


def hq_submit(d, table, balances, status, note, original):
    """HQ submits an attached report on the branch's behalf. Returns the version, or None if it was already submitted."""
    still = rest("GET", "drafts", {"select": "branch", "branch": f"eq.{d['branch']}", "date": f"eq.{d['date']}"})
    if not still:
        return None
    old = rest("GET", "subs", {"select": "version", "branch": f"eq.{d['branch']}", "date": f"eq.{d['date']}"})
    v = max([o["version"] for o in old], default=0) + 1
    rest(
        "POST",
        "subs",
        body={
            "branch": d["branch"], "date": d["date"], "version": v, "status": status,
            "cashbook_path": d["cashbook_path"], "cb_name": d["cb_name"],
            "workbook_path": d["workbook_path"], "wb_name": d["wb_name"],
            "figures": table.to_dict("records"), "balances": balances, "hq_note": note,
            "submitted_by": "HQ", "original_figures": original,
        },
    )
    rest("DELETE", "drafts", {"branch": f"eq.{d['branch']}", "date": f"eq.{d['date']}"})
    return v


def pending_ui():
    """HQ view of reports a branch has attached but not submitted: submit for the branch, or adjust and submit."""
    flash = st.session_state.pop("pending_flash", None)
    if flash:
        st.success(flash)
    try:
        rows = rest("GET", "drafts", {"select": "*", "order": "updated_at.desc", "limit": "500"})
    except RuntimeError as e:
        st.error(f"Could not read attached reports. Have you run the new SQL in Supabase? ({e})")
        return
    if not rows:
        st.info("No attached reports are waiting. Everything a branch attached has been submitted.")
        return
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Branch": r["branch"], "Date": r["date"], "Cashbook": r["cb_name"],
                    "Workbook": r["wb_name"] or "Not attached",
                    "Matches Saify report": "Yes" if r.get("matches") else "No",
                    "Last attached": core._eat(r["updated_at"]),
                }
                for r in rows
            ]
        ),
        hide_index=True,
    )
    labels = {f"{r['branch']} | {r['date']}": r for r in rows}
    d = labels[st.selectbox("Open an attached report", list(labels))]
    key = f"{d['branch']}_{d['date']}"
    rr = rest("GET", "ref", {"select": "data", "date": f"eq.{d['date']}", "branch": f"eq.{d['branch']}"})
    if not rr:
        st.warning("There is no Saify reference for this branch and date, so the report cannot be checked or submitted.")
        return
    ref = rr[0]["data"]
    rev = {v: k for k, v in core.LABEL.items()}
    base_figs = {rev[x["Mode"]]: float(x["Branch"]) for x in d["figures"]}
    base_figs = {m: base_figs.get(m, 0.0) for m in core.MODES}
    balances = d.get("balances") or []
    has_wb = bool(d.get("workbook_path"))
    table, errs, ok = core.compare(base_figs, ref, balances)
    fmt = {c: "{:,.2f}" for c in table.columns if c not in ("Mode", "OK")}

    st.subheader(f"{d['branch']} | {d['date']}")
    st.dataframe(table.style.format(fmt), hide_index=True)
    for e in errs:
        st.error(e)
    if balances:
        st.write("Balance under returns entered by the branch:")
        st.dataframe(pd.DataFrame(balances), hide_index=True)
    c1, c2 = st.columns(2)
    c1.download_button(f"Cashbook ({d['cb_name']})", get_file(d["cashbook_path"]), file_name=d["cb_name"], key=f"pcb_{key}")
    if has_wb:
        c2.download_button(f"Workbook ({d['wb_name']})", get_file(d["workbook_path"]), file_name=d["wb_name"], key=f"pwb_{key}")
    else:
        c2.warning("The branch has not attached the workbook yet, so it cannot be submitted.")

    st.write("**Option 1: submit it as it is**")
    if not ok:
        st.caption("This report does not match the Saify report, so it cannot be submitted as it is. Adjust it below.")
    if st.button("Submit for branch", disabled=not (ok and has_wb), key=f"hqsub_{key}"):
        v = hq_submit(d, table, balances, "Submitted by HQ", "Submitted by HQ on behalf of the branch.", None)
        st.session_state["pending_flash"] = (
            f"{d['branch']} {d['date']} submitted by HQ as version {v}." if v else "This report was already submitted."
        )
        st.rerun()

    with st.expander("Option 2: adjust the figures, then submit", expanded=not ok):
        ed = st.data_editor(
            pd.DataFrame({"Mode": [core.LABEL[m] for m in core.MODES], "Branch figure": [base_figs[m] for m in core.MODES]}),
            hide_index=True, disabled=["Mode"], key=f"adj_{key}",
        )
        adj = {rev[x["Mode"]]: float(x["Branch figure"] or 0) for _, x in ed.iterrows()}
        reason = st.text_input("Reason for the adjustment (required)", key=f"why_{key}")
        adj_table, adj_errs, adj_ok = core.compare(adj, ref, balances)
        st.dataframe(adj_table.style.format(fmt), hide_index=True)
        for e in adj_errs:
            st.error(e)
        if not adj_ok:
            st.caption("After your changes the report still does not match the Saify report.")
        if st.button("Adjust and submit", disabled=not (adj_ok and has_wb and reason.strip()), key=f"hqadj_{key}"):
            v = hq_submit(d, adj_table, balances, "Submitted by HQ (adjusted)", f"HQ adjustment: {reason.strip()}", d["figures"])
            st.session_state["pending_flash"] = (
                f"{d['branch']} {d['date']} adjusted and submitted by HQ as version {v}." if v else "This report was already submitted."
            )
            st.rerun()


def hq_page():
    hq_pwd = get_hq_password()
    if not hq_pwd:
        st.error("HQ password not found in Supabase (app_config).")
        return
    if st.text_input("HQ password", type="password") != hq_pwd:
        return
    t1, tp, t2, t3, t4, t5 = st.tabs(["Upload POS report", "Not submitted", "Submissions", "Daily report", "Workbooks", "Branches"])
    with t1:
        f = st.file_uploader("Detailed POS sales report (one day)", type="xlsx")
        if f and st.button("Build reference"):
            try:
                date, ref = core.build_reference(f)
            except Exception as e:
                st.error(str(e))
                return
            rest(
                "POST",
                "ref",
                {"on_conflict": "date,branch"},
                [{"date": date, "branch": b, "data": d} for b, d in ref.items()],
                "resolution=merge-duplicates",
            )
            keep = ",".join('"' + b.replace('"', "") + '"' for b in ref)
            rest("DELETE", "ref", {"date": f"eq.{date}", "branch": f"not.in.({keep})"})  # drop branches no longer in the report
            rest(
                "POST",
                "branches",
                {"on_conflict": "branch"},
                [{"branch": b, "pin": str(random.randint(1000, 9999)), "email": ""} for b in ref],
                "resolution=ignore-duplicates",
            )
            st.success(f"Reference for {date} saved: {len(ref)} branches. Branches that re-submit will match against this.")
            st.dataframe(pd.DataFrame(ref).T.round(2))
    with tp:
        pending_ui()
    with t2:
        rows = rest("GET", "subs", {"select": "id,branch,date,version,status,submitted_at", "order": "id.desc", "limit": "300"})
        st.dataframe(pd.DataFrame(rows), hide_index=True)
        sid = st.number_input("Open submission id", min_value=0, step=1)
        r = rest("GET", "subs", {"select": "*", "id": f"eq.{int(sid)}"}) if sid else []
        if r:
            s = r[0]
            st.subheader(f"{s['branch']} | {s['date']} | v{s['version']} | {s['status']}")
            if s.get("submitted_by") == "HQ":
                st.caption("Submitted by HQ on behalf of the branch.")
            st.dataframe(pd.DataFrame(s["figures"]), hide_index=True)
            if s.get("original_figures"):
                st.write("Figures the branch attached before HQ adjusted them:")
                st.dataframe(pd.DataFrame(s["original_figures"]), hide_index=True)
            if s["balances"]:
                st.write("Balance under returns:")
                st.dataframe(pd.DataFrame(s["balances"]), hide_index=True)
            st.download_button(s["cb_name"], get_file(s["cashbook_path"]), file_name=s["cb_name"], key="cb")
            st.download_button(s["wb_name"], get_file(s["workbook_path"]), file_name=s["wb_name"], key="wb")
            note = st.text_input("Note to branch (required for a query)")
            c1, c2 = st.columns(2)
            for col, label in ((c1, "Confirmed"), (c2, "Queried")):
                if col.button(label) and (label == "Confirmed" or note):
                    done = rest(
                        "PATCH",
                        "subs",
                        {"id": f"eq.{s['id']}", "status": f"eq.{s['status']}"},
                        {"status": label, "hq_note": note, "decided_at": dt.datetime.now().isoformat()},
                        "return=representation",
                    )
                    if not done:
                        st.warning("Another HQ user has just updated this submission. Reload it to see their decision.")
                        st.stop()
                    em = rest("GET", "branches", {"select": "email", "branch": f"eq.{s['branch']}"})
                    if em and em[0]["email"]:
                        send_mail(em[0]["email"], f"{s['branch']} {s['date']} v{s['version']}: {label}", note or "Your report is okay.")
                    st.success(f"Marked {label}.")
                    st.rerun()
    with t3:
        day_report_ui()
    with t4:
        workbooks_archive_ui()
    with t5:
        df = pd.DataFrame(rest("GET", "branches", {"select": "branch,pin,email", "order": "branch"}), columns=["branch", "pin", "email"])
        ed = st.data_editor(df, hide_index=True, disabled=["branch"])
        if st.button("Save branches"):
            for _, r in ed.iterrows():
                rest("PATCH", "branches", {"branch": f"eq.{r.branch}"}, {"pin": str(r.pin), "email": r.email or ""})
            st.success("Saved.")


def _render_hq_notices(branch_name, report_date):
    subs_rows = rest(
        "GET",
        "subs",
        {
            "select": "version,status,hq_note,submitted_by",
            "branch": f"eq.{branch_name}",
            "date": f"eq.{report_date}",
            "order": "id",
        },
    )
    hq_rows = [x for x in subs_rows if x.get("submitted_by") == "HQ"]
    for x in hq_rows:
        msg = f"HQ adjusted and submitted your report as version {x['version']} ({x['status']})."
        if x.get("hq_note"):
            msg += f" Note: {x['hq_note']}"
        st.info(msg)


@st.fragment(run_every="15s")
def branch_hq_banner(branch_name, report_date):
    _render_hq_notices(branch_name, report_date)


@st.fragment(run_every="15s")
def branch_live_check_and_submit(branch, date, figures, balances, cb_name, cb_bytes, wb_name, wb_bytes):
    """Re-fetches the current HQ reference every 15s so reference updates rematch automatically without refresh."""
    r = rest("GET", "ref", {"select": "data", "date": f"eq.{date}", "branch": f"eq.{branch}"})
    if not r:
        st.warning("Reference not available yet for this branch and date.")
        _render_hq_notices(branch, date)
        return

    ref = r[0]["data"]
    table, errs, ok = core.compare(figures, ref, balances)
    st.dataframe(table.style.format({c: "{:,.2f}" for c in table.columns if c not in ("Mode", "OK")}), hide_index=True)
    for e in errs:
        st.error(e)

    bal_total = round(sum(b["amount"] for b in balances), 2)
    sig = (branch, date, cb_name, len(cb_bytes), ok, bal_total)
    if st.session_state.get("snd_sig") != sig:
        st.session_state["snd_sig"] = sig
        st.session_state.pop("draft", None)
        play("match" if ok else "error")

    dsig = (sig, wb_name, len(wb_bytes) if wb_bytes is not None else None)
    if st.session_state.get("draft_sig") != dsig and st.session_state.get("submitted_sig") != sig:
        st.session_state["draft_sig"] = dsig
        save_draft(branch, date, cb_name, cb_bytes, wb_name, wb_bytes, table, balances, ok)

    if not ok:
        err_col, hq_col = st.columns(2, vertical_alignment="center")
        with err_col:
            st.error("Your report is incorrect, You cannot submit!")
        with hq_col:
            _render_hq_notices(branch, date)
    else:
        _render_hq_notices(branch, date)

    pre = st.empty()
    if ok and st.session_state.get("submitted_sig") != sig:
        _old = rest("GET", "subs", {"select": "version", "branch": f"eq.{branch}", "date": f"eq.{date}"})
        next_v = max([o["version"] for o in _old], default=0) + 1
        if wb_name and wb_bytes is not None:
            pre.success(f"Report verified: it matches the Saify report. Press Submit to save it as version {next_v}.")
        else:
            pre.warning("Report verified: it matches the Saify report, but the workbook is not attached. Attach the workbook to submit.")

    has_wb = bool(wb_name and wb_bytes is not None)
    if st.button("Submit", disabled=not (ok and has_wb), key=f"sub_btn_{branch}_{date}"):
        pre.empty()
        _finalize_branch_submission(branch, date, cb_name, cb_bytes, wb_name, wb_bytes, table, balances, sig)

    show_draft(branch, date)


def _draft_can_submit_now(branch, date, draft_row):
    """Check whether a saved draft matches current reference and has a workbook ready to submit."""
    if not draft_row.get("cashbook_path") or not draft_row.get("cb_name"):
        return False, "Missing saved cashbook.", None, []
    if not draft_row.get("workbook_path") or not draft_row.get("wb_name"):
        return False, "Missing saved workbook.", None, []
    rr = rest("GET", "ref", {"select": "data", "date": f"eq.{date}", "branch": f"eq.{branch}"})
    if not rr:
        return False, "No reference uploaded yet.", None, []
    rev = {v: k for k, v in core.LABEL.items()}
    figs = {rev[x["Mode"]]: float(x["Branch"]) for x in (draft_row.get("figures") or []) if x.get("Mode") in rev}
    figs = {m: figs.get(m, 0.0) for m in core.MODES}
    balances = draft_row.get("balances") or []
    table, _, ok = core.compare(figs, rr[0]["data"], balances)
    if not ok:
        return False, "Does not match current reference.", table, balances
    return True, "Matches current reference.", table, balances


def _submit_saved_draft_action(branch, draft_row, draft_table, draft_balances):
    cb_bytes = get_file(draft_row["cashbook_path"])
    wb_bytes = get_file(draft_row["workbook_path"])
    bal_total = round(sum(b["amount"] for b in draft_balances), 2)
    sig = (branch, draft_row["date"], draft_row["cb_name"], len(cb_bytes), True, bal_total)
    _finalize_branch_submission(
        branch=branch,
        date=draft_row["date"],
        cb_name=draft_row["cb_name"],
        cb_bytes=cb_bytes,
        wb_name=draft_row["wb_name"],
        wb_bytes=wb_bytes,
        table=draft_table,
        balances=draft_balances,
        sig=sig,
    )
    st.rerun()


def branch_unsubmitted_drafts_ui(branch, selected_date):
    """Show unsubmitted reports with attachments for this branch and let them submit, remove, or replace attachments."""
    draft_cleared_msg = st.session_state.pop("draft_cleared_msg", None)
    if draft_cleared_msg:
        st.success(draft_cleared_msg)

    try:
        draft_rows = rest(
            "GET",
            "drafts",
            {
                "select": "*",
                "branch": f"eq.{branch}",
                "order": "updated_at.desc",
                "limit": "100",
            },
        )
    except RuntimeError:
        draft_rows = []

    if not draft_rows:
        return None

    with st.expander(f"Unsubmitted reports with attachments ({len(draft_rows)})", expanded=True):
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Date": r["date"],
                        "Cashbook": r.get("cb_name") or "Not attached",
                        "Workbook": r.get("wb_name") or "Not attached",
                        "Matches Saify": "Yes" if r.get("matches") else "No",
                        "Last updated": core._eat(r["updated_at"]) if r.get("updated_at") else "",
                    }
                    for r in draft_rows
                ]
            ),
            hide_index=True,
        )

        by_date = {r["date"]: r for r in draft_rows if r.get("date")}
        target_date = selected_date if selected_date in by_date else next(iter(by_date))
        chosen = by_date[target_date]
        can_sub, status_reason, draft_table, draft_balances = _draft_can_submit_now(branch, chosen["date"], chosen)

        c_info, c_sub, c_act = st.columns([3, 1.4, 1.3], vertical_alignment="center")
        c_info.caption(
            f"Draft for **{chosen['date']}** — Cashbook: **{chosen.get('cb_name') or 'None'}** | "
            f"Workbook: **{chosen.get('wb_name') or 'None'}** ({status_reason})"
        )
        if c_sub.button(
            "Submit draft report",
            disabled=not can_sub,
            key=f"sub_draft_list_{branch}_{chosen['date']}",
        ):
            _submit_saved_draft_action(branch, chosen, draft_table, draft_balances)

        if c_act.button("Remove attachments", key=f"rm_draft_{branch}_{chosen['date']}"):
            remove_draft(branch, chosen["date"], chosen)
            ver_key = f"up_ver_{branch}_{chosen['date']}"
            st.session_state[ver_key] = st.session_state.get(ver_key, 0) + 1
            for k in ("draft_sig", "snd_sig", "submitted_sig", "draft"):
                st.session_state.pop(k, None)
            st.session_state["draft_cleared_msg"] = (
                f"Removed unsubmitted attachments for {branch} ({chosen['date']}). Attach new files below to retry."
            )
            st.rerun()

    return by_date.get(selected_date)


def branch_page():
    names = [r["branch"] for r in rest("GET", "branches", {"select": "branch", "order": "branch"})]
    dates = sorted({r["date"] for r in rest("GET", "ref", {"select": "date", "order": "date.desc", "limit": "1000"})}, reverse=True)
    if not names or not dates:
        st.info("No reference uploaded by HQ yet.")
        return
    c1, c2, c3 = st.columns(3)
    branch = c1.selectbox("Branch", names)
    pin = c2.text_input("Branch PIN", type="password")
    date = c3.selectbox("Report date", dates)
    if pin != rest("GET", "branches", {"select": "pin", "branch": f"eq.{branch}"})[0]["pin"]:
        st.info("Enter your branch PIN and press Enter to open the upload boxes." if not pin else "Incorrect PIN for this branch.")
        return
    for x in rest("GET", "subs", {"select": "version,status,hq_note", "branch": f"eq.{branch}", "date": f"eq.{date}", "order": "id"}):
        st.caption(f"Version {x['version']}: {x['status']}" + (f" | HQ: {x['hq_note']}" if x["hq_note"] else ""))

    active_draft = branch_unsubmitted_drafts_ui(branch, date)
    show_draft(branch, date)

    up_ver = st.session_state.get(f"up_ver_{branch}_{date}", 0)
    cbf = st.file_uploader("Cashbook", type="xlsx", key=f"cb_up_{branch}_{date}_{up_ver}")
    wbf = st.file_uploader("Workbook (detailed sales report)", type=["xlsx", "xls", "csv"], key=f"wb_up_{branch}_{date}_{up_ver}")

    # Notification 1: what has been attached
    if cbf and wbf:
        st.success(f"Attached: cashbook ({cbf.name}) and workbook ({wbf.name}).")
    elif cbf:
        st.warning(f"Cashbook attached ({cbf.name}). The workbook is not attached yet, and you need it to submit.")
    elif wbf:
        st.warning(f"Workbook attached ({wbf.name}). Attach the cashbook so your report can be checked.")
    elif active_draft:
        can_sub, status_reason, draft_table, draft_balances = _draft_can_submit_now(branch, date, active_draft)
        d_msg_col, d_btn_col = st.columns([3, 1.3], vertical_alignment="center")
        d_msg_col.info(
            f"Saved draft for {date}: cashbook ({active_draft.get('cb_name') or 'none'}) and "
            f"workbook ({active_draft.get('wb_name') or 'none'}) — {status_reason}"
        )
        if d_btn_col.button(
            "Submit draft report",
            disabled=not can_sub,
            key=f"sub_draft_inline_{branch}_{date}",
        ):
            _submit_saved_draft_action(branch, active_draft, draft_table, draft_balances)

    if not cbf:
        branch_hq_banner(branch, date)
        return

    day = int(date[-2:])
    try:
        sheet, fday, fbranch, figures = core.parse_cashbook(cbf, day)
    except ValueError as e:
        st.error(str(e))
        return
    if fday and fday != day:
        st.error(f"Sheet '{sheet}' is dated day {fday}, but the report day is {day}.")
        return
    st.caption(f"Using sheet '{sheet}'")
    if fbranch and fbranch != branch:
        st.error(f"The cashbook is for {fbranch}, not {branch}.")
        return
    r = rest("GET", "ref", {"select": "data", "date": f"eq.{date}", "branch": f"eq.{branch}"})
    if not r:
        st.warning("Reference not available yet for this branch and date.")
        return
    ref = r[0]["data"]
    over = [core.LABEL[m] for m in core.MODES if figures[m] - ref.get(m, 0) > core.TOL]
    balances = []
    if over:
        st.info("Your figure is above the POS for: " + ", ".join(over) + ". Enter any balance under returns below if any")
        ed = st.data_editor(
            pd.DataFrame(
                {
                    "Mode": pd.Series(dtype=str),
                    "Amount": pd.Series(dtype=float),
                    "Original invoice": pd.Series(dtype=str),
                    "Replacement invoice": pd.Series(dtype=str),
                    "Reason": pd.Series(dtype=str),
                }
            ),
            num_rows="dynamic",
            column_config={"Mode": st.column_config.SelectboxColumn(options=[core.LABEL[m] for m in core.MODES])},
        )
        rev = {v: k for k, v in core.LABEL.items()}
        for _, x in ed.dropna(how="all").iterrows():
            if not (
                x["Mode"] in rev
                and (x["Amount"] or 0) > 0
                and all(str(x[c]).strip() not in ("", "nan", "None") for c in ["Original invoice", "Replacement invoice", "Reason"])
            ):
                st.error("Each balance row needs a mode, an amount above 0, both invoice numbers and a reason.")
                return
            balances.append(
                {
                    "mode": rev[x["Mode"]],
                    "amount": float(x["Amount"]),
                    "original": x["Original invoice"],
                    "replacement": x["Replacement invoice"],
                    "reason": x["Reason"],
                }
            )

    cb_bytes = cbf.getvalue()
    wb_bytes = wbf.getvalue() if wbf else None
    branch_live_check_and_submit(
        branch=branch,
        date=date,
        figures=figures,
        balances=balances,
        cb_name=cbf.name,
        cb_bytes=cb_bytes,
        wb_name=wbf.name if wbf else None,
        wb_bytes=wb_bytes,
    )


st.title("Daily Sales Report Portal")
role = st.radio("I am", ["Branch", "HQ"], horizontal=True)
try:
    {"Branch": branch_page, "HQ": hq_page}[role]()
except (RuntimeError, requests.RequestException) as e:
    st.error(f"Could not reach Supabase: {e}")
