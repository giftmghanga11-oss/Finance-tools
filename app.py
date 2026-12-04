import streamlit as st
from pathlib import Path

BASE_DIR = Path(__file__).parent
ICON_PATH = BASE_DIR / "mpesa_icon.png"

st.set_page_config(
    page_title="Gift's Finance Tools",
    page_icon="💼",
    layout="wide"
)

# Define pages
report = st.Page("views/report.py", title="Report")
bank = st.Page("views/bank_recons.py", title="Bank Recons")
mpesa = st.Page(
    "views/mpesa_statement_consolidator.py",
    title="M-Pesa Statement Consolidator"
)
c2b = st.Page("views/c2b_form_filler.py", title="M-Pesa C2B Form Filler")

pages = [report, bank, mpesa, c2b]

# Hide default navigation
st.navigation(pages, position="hidden")

# Custom navigation
with st.sidebar:
    st.title("Gift's Finance Tools")
    st.divider()

    st.page_link(report, label="📊 Report")
    st.page_link(bank, label="🏦 Bank Recons")

    col1, col2 = st.columns([1, 5])

    with col1:
        if ICON_PATH.exists():
            st.image(str(ICON_PATH), width=28)
        else:
            st.write("📱")

    with col2:
        st.page_link(mpesa, label="M-Pesa Statement Consolidator")

    st.page_link(c2b, label="📝 M-Pesa C2B Form Filler")

# Run navigation
st.navigation(pages, position="hidden").run()
