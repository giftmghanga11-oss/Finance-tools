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

from openpyxl.styles import Font, PatternFill
import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components
import core

ROOT = Path(__file__).resolve().parent.parent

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
    d = st.session_state.get("draft")
    if not d or d["key"] != (branch, date):
        return
    st.success(f"Report verified and saved (version {d['v']}). Send it to accounts now:")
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

    def highlight_unsubmitted(row):
        if str(row.get("Submitted", "")).strip().lower() == "no":
            return ["background-color: #FFC7CE; color: #9C0006;"] * len(row)
        return [""] * len(row)

    st.dataframe(summary.style.apply(highlight_unsubmitted, axis=1), hide_index=True)

    unsubmitted_fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
    unsubmitted_font = Font(color="9C0006")

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl")
