import streamlit as st
from pathlib import Path

BASE_DIR = Path(__file__).parent
ICON_PATH = BASE_DIR / "mpesa_icon.png"

st.set_page_config(page_title="Gift's Finance Tools", page_icon="💼", layout="wide")

report = st.Page("views/report.py", title="Report")
bank = st.Page("views/bank_recons.py", title="Bank Recons")
mpesa = st.Page("views/mpesa_statement_consolidator.py", title="M-Pesa Statement Consolidator")
c2b = st.Page("views/c2b_form_filler.py", title="M-Pesa C2B Form Filler")

pages = [report, bank, mpesa, c2b]

# Call navigation ONCE and reuse it
nav = st.navigation(pages, position="hidden")

# Align the icon with the emoji in the other links
st.markdown(
    """
    <style>
    section[data-testid="stSidebar"] div[data-testid="stImage"] {
        padding-left: 0.5rem;   /* match page_link's inner padding */
    }
    section[data-testid="stSidebar"] div[data-testid="stImage"] img {
        margin: 0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.title("Gift's Finance Tools")
    st.divider()

    # M-Pesa link with custom icon, now first
    col1, col2 = st.columns([1, 6], gap="small", vertical_alignment="center")
    with col1:
        if ICON_PATH.exists():
            st.image(str(ICON_PATH), width=22)
        else:
            st.write("📱")
    with col2:
        st.page_link(mpesa, label="M-Pesa Statement Consolidator")

    st.page_link(report, label="📊 Report")
    st.page_link(bank, label="🏦 Bank Recons")
    st.page_link(c2b, label="📝 M-Pesa C2B Form Filler")

nav.run()
