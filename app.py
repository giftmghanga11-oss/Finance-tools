import streamlit as st
from pathlib import Path

# Application directory
BASE_DIR = Path(__file__).parent

# M-Pesa icon location
ICON_PATH = BASE_DIR / "mpesa_icon.png"

# Page configuration
st.set_page_config(
    page_title="Gift's Finance Tools",
    page_icon=str(ICON_PATH) if ICON_PATH.exists() else "💼",
    layout="wide"
)

# Sidebar branding
with st.sidebar:
    if ICON_PATH.exists():
        st.image(str(ICON_PATH), width=100)

    st.title("Gift's Finance Tools")
    st.caption("Finance | Reconciliation | Analytics")

    st.divider()

# Application pages
pages = [
    st.Page("views/report.py", title="Report", icon="📊"),
    st.Page("views/bank_recons.py", title="Bank Recons", icon="🏦"),
    st.Page(
        "views/mpesa_statement_consolidator.py",
        title="M-Pesa Statement Consolidator",
        icon="📱"
    ),
    st.Page(
        "views/c2b_form_filler.py",
        title="M-Pesa C2B Form Filler",
        icon="📝"
    ),
]

# Navigation
st.navigation(pages).run()
