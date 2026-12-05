from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st

# ------------------------------------------------------------------
# Settings
# ------------------------------------------------------------------
ROOT = Path(__file__).parent.parent   # project root (where app.py and the icons live)
HEADER_BG = "#0d1b2a"                 # plain colour of the title section (same navy as the app)
SIDE_PAD = "3rem"                     # left/right padding of the page

APPS = [
    {"title": "Report",
     "icon": ROOT / "reports_icon.png",
     "fallback": "📊",
     "page": "views/report.py"},
    {"title": "Bank Recons",
     "icon": ROOT / "bank_icon.png",
     "fallback": "🏦",
     "page": "views/bank_recons.py"},
    {"title": "M-Pesa Statement Consolidator",
     "icon": ROOT / "mpesa_icon.png",
     "fallback": "📱",
     "page": "views/mpesa_statement_consolidator.py"},
    {"title": "M-Pesa C2B Form Filler",
     "icon": None,                    # no image yet: shows the emoji instead
     "fallback": "📝",
     "page": "views/c2b_form_filler.py"},
]

# ------------------------------------------------------------------
# Greeting (Streamlit Cloud runs on UTC, so use Nairobi time)
# ------------------------------------------------------------------
hour = datetime.now(ZoneInfo("Africa/Nairobi")).hour
if hour < 12:
    greeting = "Good morning"
elif hour < 17:
    greeting = "Good afternoon"
else:
    greeting = "Good evening"

# ------------------------------------------------------------------
# Styles (this page only)
# The patterned background is left untouched: only the title block is
# painted a plain colour, so the pattern shows from the faded line down.
# ------------------------------------------------------------------
st.markdown(
    f"""
    <style>
    [data-testid="stHeader"] {{ background: transparent; }}
    .block-container {{
        padding: 0 {SIDE_PAD} 3rem {SIDE_PAD} !important;
        max-width: 100% !important;
    }}
    .home-header {{
        background: {HEADER_BG};
        margin: 0 -{SIDE_PAD};
        padding: 4.5rem {SIDE_PAD} 1.6rem {SIDE_PAD};
    }}
    .home-header h1 {{ margin: 0; padding: 0; font-size: 2.2rem; }}
    .home-header p  {{ margin: .4rem 0 0 0; color: #9fb0c3; font-size: 1rem; }}
    .fade-line {{
        height: 1px;
        margin: 0 -{SIDE_PAD} 2rem -{SIDE_PAD};
        background: linear-gradient(90deg, transparent, rgba(230,237,243,.55), transparent);
    }}
    [data-testid="stPageLink"] a {{
        justify-content: center;
        font-weight: 600;
    }}
    </style>
    <div class="home-header">
        <h1>Gift's Finance Tools</h1>
        <p>{greeting}, Gift</p>
    </div>
    <div class="fade-line"></div>
    """,
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------
# My Apps: 2 x 2 grid, icon + app name only
# ------------------------------------------------------------------
st.subheader("My Apps")


def app_card(app):
    with st.container(border=True):
        left, mid, right = st.columns([1, 2, 1])
        with mid:
            if app["icon"] is not None and app["icon"].exists():
                st.image(str(app["icon"]), use_container_width=True)
            else:
                st.markdown(
                    f"<div style='text-align:center;font-size:3.5rem;line-height:1.2'>{app['fallback']}</div>",
                    unsafe_allow_html=True,
                )
        st.page_link(app["page"], label=app["title"], use_container_width=True)


for i in range(0, len(APPS), 2):
    cols = st.columns(2, gap="large")
    for col, app in zip(cols, APPS[i:i + 2]):
        with col:
            app_card(app)
