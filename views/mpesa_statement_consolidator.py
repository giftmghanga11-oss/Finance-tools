import hashlib
from collections import Counter
from pathlib import Path

import pandas as pd
import streamlit as st

from converter import build_workbook, load_branches, mapping_csv, output_name, process_zip
import movement_report as _mb
from movement_report import (branch_totals, build_movement_workbook,
                            movement_output_name, read_movement)
from summary_sheet import add_summary_sheet

ROOT_DIR = Path(__file__).resolve().parent.parent
ICON_PATH = ROOT_DIR / "mpesa_icon.png"

BRANCHES_PATH = Path(__file__).parent / "branches.csv"
if not BRANCHES_PATH.exists():
    BRANCHES_PATH = ROOT_DIR / "branches.csv"

# ---------- Styling ----------
st.markdown(
    """
    <style>
    .block-container { padding-top: 2.5rem; max-width: 1100px; }
    h1 { font-size: 2rem !important; margin-bottom: 0 !important; padding: 0 !important; }
    .subtitle { color: #9fb0c3; margin: 0 0 1.25rem 0; font-size: 0.95rem; }
    .step { font-size: 0.75rem; font-weight: 700; letter-spacing: .08em;
            text-transform: uppercase; color: #00c853; margin: 1.5rem 0 .25rem 0; }

    /* Tomato red download buttons */
    .st-key-dl_workbook button,
    .st-key-dl_csv button,
    .st-key-dl_movement button {
        background-color: #FF6347;
        border: 1px solid #FF6347;
        color: #ffffff;
    }
    .st-key-dl_workbook button:hover,
    .st-key-dl_csv button:hover,
    .st-key-dl_movement button:hover {
        background-color: #E5533A;
        border-color: #E5533A;
        color: #ffffff;
    }
    .st-key-dl_workbook button p,
    .st-key-dl_csv button p,
    .st-key-dl_movement button p { color: #ffffff; font-weight: 600; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- Header ----------
col_icon, col_title = st.columns([1, 14], vertical_alignment="center", gap="small")
with col_icon:
    if ICON_PATH.exists():
        st.image(str(ICON_PATH), width=44)
    else:
        st.markdown("## 📒")
with col_title:
    st.title("M-Pesa Statement Consolidator")
st.markdown(
    '<p class="subtitle">Upload a zip of branch statements and get one workbook '
    "with a sheet per branch, plus a SUMMARY sheet at the end.</p>",
    unsafe_allow_html=True,
)

# ---------- Step 1: Upload ----------
st.markdown('<div class="step">Step 1 · Upload</div>', unsafe_allow_html=True)
with st.container(border=True):
    zf = st.file_uploader(
        "Zipped folder of branch statements",
        type=["zip"],
        help="Accepts .xlsx, .xlsm, .xls and .csv statements inside the zip. "
             "Duplicate files are skipped automatically.",
    )
if not zf:
    st.info("Drop your zip above to get started.", icon="📂")
    st.stop()

data = zf.getvalue()
zid = hashlib.md5(data).hexdigest()[:8]

try:
    mapping = load_branches(BRANCHES_PATH)
except Exception as e:
    st.error(f"Couldn't read branches.csv ({BRANCHES_PATH}): {e}")
    st.stop()

with st.spinner("Reading statements..."):
    try:
        res = process_zip(data, mapping)
    except Exception as e:
        st.error(f"Couldn't read that zip: {e}")
        st.stop()

sts = res["statements"]
if not sts:
    st.error("No valid M-Pesa statements found in the zip.")
    if res["rejected"]:
        with st.expander(f"Rejected files ({len(res['rejected'])})", expanded=True):
            st.dataframe(pd.DataFrame(res["rejected"], columns=["File", "Reason"]),
                         hide_index=True, width="stretch")
    st.stop()

new = [s for s in sts if s.is_new]
mismatch = [s for s in sts if s.check == "Totals don't match"]
main_period = Counter(s.period for s in sts).most_common(1)[0][0]
odd = [s for s in sts if s.period != main_period]

# ---------- Step 2: Review ----------
st.markdown('<div class="step">Step 2 · Review</div>', unsafe_allow_html=True)

m = st.columns(4)
m[0].metric("Branches", len(sts), border=True)
m[1].metric("Duplicates skipped", len(res["skipped"]), border=True)
m[2].metric("New branches", len(new), border=True)
m[3].metric("Files rejected", len(res["rejected"]), border=True)

st.caption(f"Statement date: **{main_period[0][:10]}**  ·  File: {zf.name}")

if not odd and not mismatch and not res["rejected"]:
    st.success("All statements are for the same day and every totals check passed.", icon="✅")
if odd:
    st.warning(
        "Different day: "
        + ", ".join(f"**{s.sheet_name}** ({s.period[0][:10]})" for s in odd),
        icon="📅",
    )
if mismatch:
    st.warning(
        "Totals don't match: " + ", ".join(f"**{s.sheet_name}**" for s in mismatch),
        icon="⚠️",
    )

if new:
    with st.container(border=True):
        st.markdown("**New branches**")
        st.caption("These short codes aren't in branches.csv. Confirm or edit the sheet names.")
        ed = st.data_editor(
            pd.DataFrame({"Short code": [s.short_code for s in new],
                          "Account holder": [s.holder for s in new],
                          "Sheet name": [s.sheet_name for s in new]}),
            disabled=["Short code", "Account holder"], hide_index=True,
            width="stretch", key=f"new_{zid}")
        for s, n in zip(new, ed["Sheet name"]):
            s.sheet_name = str(n).strip() or s.sheet_name

n_skip, n_rej, n_ign = len(res["skipped"]), len(res["rejected"]), len(res["ignored"])
tab_branches, tab_issues = st.tabs(
    ["Branches in the workbook", f"Skipped & rejected ({n_skip + n_rej + n_ign})"]
)

with tab_branches:
    table = pd.DataFrame({
        "Sheet": [s.sheet_name for s in sts],
        "Short code": [s.short_code for s in sts],
        "Transactions": [s.n_txn for s in sts],
        "Totals check": ["✅ OK" if s.check == "OK" else f"⚠️ {s.check}" for s in sts],
        "File": [Path(s.file).name for s in sts],
    })
    st.dataframe(
        table, hide_index=True, width="stretch", height=380,
        column_config={
            "Transactions": st.column_config.NumberColumn(format="%d"),
            "Totals check": st.column_config.TextColumn(width="medium"),
        },
    )

with tab_issues:
    if not (n_skip or n_rej or n_ign):
        st.write("Nothing was skipped, rejected or ignored.")
    for title, items, two_col in [("Duplicates skipped", res["skipped"], True),
                                  ("Rejected files", res["rejected"], True),
                                  ("Ignored (not a statement file type)", res["ignored"], False)]:
        if items:
            st.markdown(f"**{title}** ({len(items)})")
            if two_col:
                st.dataframe(pd.DataFrame(items, columns=["File", "Reason"]),
                             hide_index=True, width="stretch")
            else:
                st.write("\n".join(f"- {i}" for i in items))

# ---------- Step 3: Customer movement batch (optional) ----------
st.markdown('<div class="step">Step 3 · Customer movement batch (optional)</div>',
            unsafe_allow_html=True)
with st.container(border=True):
    mf = st.file_uploader(
        "Customer Movement Batch - Payment Wise (from the POS)",
        type=["xlsx", "xlsm", "csv"],
        key="movement_upload",
        help="Optional. Gives you Store account (receipted payments kept for later) "
             "and Sales per branch, with live formulas.",
    )
    st.caption("Store account = Is Debit is 0 and AMOUNT is positive. "
               "Sales = Is Debit is 1 with a positive AMOUNT, plus Is Debit is 0 with a negative AMOUNT.")

mv_df = None
if mf:
    try:
        mv_df = read_movement(mf.getvalue(), mf.name)
    except Exception as e:
        st.error(f"Couldn't read the movement batch: {e}")

if mv_df is not None:
    totals = branch_totals(mv_df)
    mm = st.columns(3)
    mm[0].metric("Store account (all branches)", f"{totals['Store account'].sum():,.2f}", border=True)
    mm[1].metric("Sales (all branches)", f"{totals['Sales'].sum():,.2f}", border=True)
    mm[2].metric("Transactions", len(mv_df), border=True)

    st.caption(f"Movement batch module: {getattr(_mb, 'REPORT_VERSION', 'OLD VERSION')} · {_mb.__file__}")
    mv_bytes, mv_extra = build_movement_workbook(mv_df)
    if mv_extra:
        st.warning(
            "Project codes not in the standard branch list (added as extra columns): "
            + ", ".join(f"**{x}**" for x in mv_extra),
            icon="⚠️",
        )
    shown = totals.sort_values("Store account", ascending=False)
    with st.expander("Store account and sales per branch", expanded=False):
        st.dataframe(
            shown, hide_index=True, width="stretch", height=380,
            column_config={
                "Store account": st.column_config.NumberColumn(format="%.2f"),
                "Sales": st.column_config.NumberColumn(format="%.2f"),
            },
        )
    st.download_button(
        "⬇️ Download movement batch report", mv_bytes,
        file_name=movement_output_name(mv_df), type="primary", width="stretch",
        key="dl_movement",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

# ---------- Step 4: Download ----------
st.markdown('<div class="step">Step 4 · Download</div>', unsafe_allow_html=True)
with st.container(border=True):
    blank = st.checkbox("Keep an empty 'Sheet1' at the front (as in your current file)", value=True)
    st.caption("A SUMMARY sheet is added automatically as the last sheet.")
    d = st.columns(2)
    with d[0]:
        st.download_button(
            "⬇️ Download consolidated workbook",
            add_summary_sheet(build_workbook(sts, blank)),
            file_name=output_name(sts), type="primary", width="stretch",
            key="dl_workbook",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    if new:
        with d[1]:
            st.download_button(
                "⬇️ Download updated branches.csv", mapping_csv(sts, mapping),
                file_name="branches.csv", mime="text/csv", width="stretch",
                key="dl_csv")
        st.caption("Replace branches.csv in your GitHub repo with this file "
                   "so the new names are remembered.")
