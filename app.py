import streamlit as st
from pathlib import Path

BASE_DIR = Path(__file__).parent
ICON_PATH = BASE_DIR / "mpesa_icon.png"

st.set_page_config(
    page_title="Gift's Finance Tools",
    page_icon="💼",
    layout="wide"
)

pages = [
    st.Page(
        "views/report.py",
        title="Report",
        icon="📊"
    ),

    st.Page(
        "views/bank_recons.py",
        title="Bank Recons",
        icon="🏦"
    ),

    st.Page(
        "views/mpesa_statement_consolidator.py",
        title="M-Pesa Statement Consolidator",
        icon=str(ICON_PATH) if ICON_PATH.exists() else "📱"
    ),

    st.Page(
        "views/c2b_form_filler.py",
        title="M-Pesa C2B Form Filler",
        icon="📝"
    ),
]

st.navigation(pages).run()
