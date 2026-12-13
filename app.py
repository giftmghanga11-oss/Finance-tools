import streamlit as st

st.set_page_config(
    page_title="Gift's Finance Tools",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="collapsed",
)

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

    /* No sidebar at all */
    section[data-testid="stSidebar"],
    [data-testid="stSidebarCollapsedControl"],
    [data-testid="collapsedControl"] { display: none !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- Pages (Home is the landing page) ----------
home = st.Page("views/home.py", title="Home", default=True)
mpesa = st.Page("views/mpesa_statement_consolidator.py", title="M-Pesa Statement Consolidator")
report = st.Page("views/report.py", title="Report Generator")
bank = st.Page("views/bank_recons.py", title="Bank Reconciliation")
c2b = st.Page("views/c2b_form_filler.py", title="M-Pesa C2B Form Filler")
daily_sales = st.Page("views/daily_sales.py", title="Daily Sales Report Portal")

nav = st.navigation([home, report, mpesa, bank, c2b, daily_sales], position="hidden")

# On every page except Home, show a way back
if nav.title != "Home":
    if st.button("Back to apps", icon=":material/arrow_back:", key="back_home"):
        st.switch_page(home)

nav.run()
