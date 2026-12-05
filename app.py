import streamlit as st
from pathlib import Path

BASE_DIR = Path(__file__).parent
MPESA_ICON = BASE_DIR / "mpesa_icon.png"
REPORTS_ICON = BASE_DIR / "reports_icon.png"
BANK_ICON = BASE_DIR / "bank_icon.png"

st.set_page_config(page_title="Gift's Finance Tools", page_icon="💼", layout="wide")

# ---------- Global look: navy with faded hexagons ----------
st.markdown(
    """
    <style>
    .stApp {
        background-color: #0d1b2a;
        background-image:
            linear-gradient(to bottom, rgba(13,27,42,0) 0%, rgba(13,27,42,0.85) 100%),
            url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='56' height='100' viewBox='0 0 56 100'%3E%3Cg fill='none' stroke='%231f3b5c' stroke-opacity='0.55' stroke-width='1.5'%3E%3Cpath d='M28 66L0 50L0 16L28 0L56 16L56 50L28 66L28 100'/%3E%3Cpath d='M28 0L28 34L0 50L0 84L28 100L56 84L56 50L28 34'/%3E%3C/g%3E%3C/svg%3E");
        background-attachment: fixed;
    }
    [data-testid="stHeader"] { background: transparent; }

    /* Align the custom icons in the sidebar */
    section[data-testid="stSidebar"] div[data-testid="stImage"] { padding-left: 0.5rem; }
    section[data-testid="stSidebar"] div[data-testid="stImage"] img { margin: 0; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- Pages (Home is the landing page) ----------
home = st.Page("views/home.py", title="Home", default=True)
mpesa = st.Page("views/mpesa_statement_consolidator.py", title="M-Pesa Statement Consolidator")
report = st.Page("views/report.py", title="Report")
bank = st.Page("views/bank_recons.py", title="Bank Recons")
c2b = st.Page("views/c2b_form_filler.py", title="M-Pesa C2B Form Filler")

pages = [home, mpesa, report, bank, c2b]

# Call navigation once, hidden, and use our own sidebar menu
nav = st.navigation(pages, position="hidden")

ICON_SIZE = 22


def nav_item(page, label, icon_path=None, fallback="•"):
    """One sidebar row: image icon (or emoji fallback) + page link."""
    col1, col2 = st.columns([1, 6], gap="small", vertical_alignment="center")
    with col1:
        if icon_path is not None and icon_path.exists():
            st.image(str(icon_path), width=ICON_SIZE)
        else:
            st.write(fallback)
    with col2:
        st.page_link(page, label=label)


with st.sidebar:
    st.title("Gift's Finance Tools")
    st.divider()

    nav_item(home, "Home", None, "🏠")
    nav_item(report, "Report", REPORTS_ICON, "📊")
    nav_item(mpesa, "M-Pesa Statement Consolidator", MPESA_ICON, "📱")
    nav_item(bank, "Bank Recons", BANK_ICON, "🏦")
    nav_item(c2b, "M-Pesa C2B Form Filler", None, "📝")

nav.run()
