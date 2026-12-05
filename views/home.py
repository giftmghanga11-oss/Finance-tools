import base64
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st

# ------------------------------------------------------------------
# Settings
# ------------------------------------------------------------------
ROOT = Path(__file__).parent.parent
SIDE_PAD = "3rem"

APPS = [
    {
        "slug": "report",
        "title": "Report",
        "icon": ROOT / "reports_icon.png",
        "fallback": "📊",
        "page": "views/report.py",
    },
    {
        "slug": "bank_recons",
        "title": "Bank Recons",
        "icon": ROOT / "bank_icon.png",
        "fallback": "🏦",
        "page": "views/bank_recons.py",
    },
    {
        "slug": "mpesa_consolidator",
        "title": "M-Pesa Statement Consolidator",
        "icon": ROOT / "mpesa_icon.png",
        "fallback": "📱",
        "page": "views/mpesa_statement_consolidator.py",
    },
    {
        "slug": "c2b_form_filler",
        "title": "M-Pesa C2B Form Filler",
        "icon": ROOT / "c2b_icon.png",
        "fallback": "📝",
        "page": "views/c2b_form_filler.py",
    },
]

SLUG_TO_PAGE = {app["slug"]: app["page"] for app in APPS}

# Handle direct icon clicks passed via query parameter
selected_slug = st.query_params.get("app")
if selected_slug in SLUG_TO_PAGE:
    st.query_params.clear()
    st.switch_page(SLUG_TO_PAGE[selected_slug])


@st.cache_data(show_spinner=False)
def img_to_data_uri(path_str: str) -> str:
    data = Path(path_str).read_bytes()
    b64 = base64.b64encode(data).decode("ascii")
    return f"data:image/png;base64,{b64}"


# ------------------------------------------------------------------
# Greeting (Streamlit Cloud runs on UTC, so use Nairobi time)
# ------------------------------------------------------------------
hour = datetime.now(ZoneInfo("Africa/Nairobi")).hour
if hour < 12:
    greeting = "Good morning,"
elif hour < 17:
    greeting = "Good afternoon,"
else:
    greeting = "Good evening,"

# ------------------------------------------------------------------
# Styles (this page only)
# ------------------------------------------------------------------
st.markdown(
    f"""
    <style>
    [data-testid="stHeader"] {{
        display: none !important;
    }}
    .block-container {{
        padding: 5.8rem {SIDE_PAD} 3rem {SIDE_PAD} !important;
        max-width: 100% !important;
    }}
    .sticky-topbar {{
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        z-index: 999;
        background: rgba(13, 27, 42, 0.94);
        backdrop-filter: blur(8px);
        border-bottom: 1px solid rgba(230, 237, 243, 0.22);
        padding: 0.7rem {SIDE_PAD};
        display: flex;
        flex-direction: column;
        align-items: flex-start;
        gap: 0.15rem;
    }}
    .sticky-topbar h1 {{
        margin: 0;
        padding: 0;
        font-size: 1.35rem;
        line-height: 1.2;
        color: #f0f6fc;
    }}
    .sticky-topbar p {{
        margin: 0;
        color: #9fb0c3;
        font-size: 0.9rem;
    }}
    /* Wrap the entire My Apps block (heading + all rows of icons) in one faint shape */
    [data-testid="stVerticalBlock"]:has(.my-apps-marker) {{
        background: rgba(255, 255, 255, 0.035);
        border: 1px solid rgba(230, 237, 243, 0.08);
        border-radius: 22px;
        padding: 1.5rem 2rem 2rem 2rem !important;
    }}
    .my-apps-title {{
        margin: 0 0 1.25rem 0;
        font-size: 1.25rem;
        font-weight: 600;
        color: #f0f6fc;
    }}
    .icon-link {{
        display: block;
        width: 100%;
        text-decoration: none !important;
        border: none !important;
        outline: none !important;
        background: transparent !important;
        box-shadow: none !important;
        transition: transform 0.15s ease;
    }}
    .icon-link:hover {{
        transform: translateY(-3px);
    }}
    .icon-link img {{
        display: block;
        width: 100%;
        height: auto;
        border: none !important;
        outline: none !important;
        box-shadow: none !important;
        border-radius: 16px;
    }}
    .icon-fallback {{
        display: flex;
        align-items: center;
        justify-content: center;
        height: 140px;
        font-size: 3.5rem;
    }}
    [data-testid="stPageLink"] a {{
        justify-content: center;
        font-weight: 600;
    }}
    </style>

    <div class="sticky-topbar">
        <h1>Gift's Finance Tools</h1>
        <p>{greeting}</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------
# My Apps: single faint rounded block from "My Apps" down past the last icon
# ------------------------------------------------------------------
apps_box = st.container()
with apps_box:
    st.markdown(
        '<div class="my-apps-marker"></div><div class="my-apps-title">My Apps</div>',
        unsafe_allow_html=True,
    )

    def app_card(app):
        left, mid, right = st.columns([1, 2, 1])
        with mid:
            if app["icon"] is not None and app["icon"].exists():
                src = img_to_data_uri(str(app["icon"]))
                inner = f'<img src="{src}" alt="{app["title"]}" />'
            else:
                inner = f'<div class="icon-fallback">{app["fallback"]}</div>'

            st.markdown(
                f'<a class="icon-link" href="?app={app["slug"]}" target="_self">{inner}</a>',
                unsafe_allow_html=True,
            )
        st.page_link(app["page"], label=app["title"], use_container_width=True)

    for i in range(0, len(APPS), 2):
        cols = st.columns(2, gap="large")
        for col, app in zip(cols, APPS[i : i + 2]):
            with col:
                app_card(app)
