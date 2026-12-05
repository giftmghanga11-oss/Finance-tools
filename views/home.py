import base64
from datetime import datetime
import json
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st
import streamlit.components.v1 as components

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

CONTACT_CHANNELS = [
    {
        "platform": "Facebook",
        "badge": "FB",
        "accent": "#1877F2",
        "handle": "Gift Oben",
        "detail": "Connect on Facebook for updates and messages",
        "cta_label": "Open Facebook",
        "url": "https://www.facebook.com/",
    },
    {
        "platform": "LinkedIn",
        "badge": "IN",
        "accent": "#0A66C2",
        "handle": "Gift Mwanyumba",
        "detail": "Finance, accounting, and analytics profile",
        "cta_label": "View LinkedIn",
        "url": "https://www.linkedin.com/in/gift-mwanyumba-aaa2162b4",
    },
    {
        "platform": "Instagram",
        "badge": "IG",
        "accent": "#E1306C",
        "handle": "Gift_oben",
        "detail": "Follow along on Instagram",
        "cta_label": "Open Instagram",
        "url": "https://www.instagram.com/gift_oben",
    },
    {
        "platform": "WhatsApp",
        "badge": "WA",
        "accent": "#25D366",
        "handle": "+254 794902053",
        "detail": "Direct chat on WhatsApp for quick coordination",
        "cta_label": "Chat on WhatsApp",
        "url": "https://wa.me/254794902053",
    },
    {
        "platform": "Direct Messaging",
        "badge": "MSG",
        "accent": "#38BDF8",
        "handle": "giftmghanga11@gmail.com",
        "detail": "Send a direct email for inquiries",
        "cta_label": "Send Email",
        "url": "mailto:giftmghanga11@gmail.com?subject=Inquiry%20from%20Gift's%20Finance%20Tools",
    },
    {
        "platform": "Streamlit",
        "badge": "ST",
        "accent": "#A855F7",
        "handle": "giftmghanga11-oss",
        "detail": "Explore Python automation, reconciliations, and business solutions",
        "cta_label": "Visit Streamlit",
        "url": "https://share.streamlit.io/user/giftmghanga11-oss",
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
    /* My Apps container */
    [data-testid="stVerticalBlock"]:has(.my-apps-marker) {{
        background: rgba(255, 255, 255, 0.035);
        border: 1px solid rgba(230, 237, 243, 0.08);
        border-radius: 22px;
        padding: 1.5rem 2rem 2rem 2rem !important;
        margin-bottom: 1.75rem;
    }}
    /* Full-width Contact Me container aligned with SIDE_PAD */
    [data-testid="stVerticalBlock"]:has(.contact-marker) {{
        background: rgba(255, 255, 255, 0.035);
        border: 1px solid rgba(230, 237, 243, 0.08);
        border-radius: 22px;
        margin-left: -{SIDE_PAD} !important;
        margin-right: -{SIDE_PAD} !important;
        width: calc(100% + ({SIDE_PAD} * 2)) !important;
        padding: 1.5rem {SIDE_PAD} 1.75rem {SIDE_PAD} !important;
        margin-bottom: 1.75rem;
    }}
    [data-testid="stVerticalBlock"]:has(.contact-marker) [data-testid="stCustomComponentV1"],
    [data-testid="stVerticalBlock"]:has(.contact-marker) iframe {{
        width: 100% !important;
        max-width: 100% !important;
    }}
    .section-heading {{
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
        '<div class="my-apps-marker"></div><div class="section-heading">My Apps</div>',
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

# ------------------------------------------------------------------
# Contact Section: full-width auto-transitioning channel showcase
# ------------------------------------------------------------------
contact_box = st.container()
with contact_box:
    st.markdown(
        '<div class="contact-marker"></div><div class="section-heading">Contact Me</div>',
        unsafe_allow_html=True,
    )

    channels_json = json.dumps(CONTACT_CHANNELS)
    carousel_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <style>
        * {{ box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
        html, body {{ width: 100%; margin: 0; background: transparent; color: #f0f6fc; }}
        .stage {{
          width: 100%;
          position: relative;
          border-radius: 18px;
          background: rgba(13, 27, 42, 0.72);
          border: 1px solid rgba(230, 237, 243, 0.12);
          padding: 1.5rem 2.25rem;
          overflow: hidden;
        }}
        .slide {{
          width: 100%;
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 2rem;
          transition: opacity 0.45s ease, transform 0.45s ease;
        }}
        .slide.is-fading {{
          opacity: 0;
          transform: translateY(8px);
        }}
        .left-group {{
          flex: 1 1 auto;
          display: flex;
          align-items: center;
          gap: 1.35rem;
          min-width: 0;
        }}
        .badge {{
          flex: 0 0 auto;
          width: 68px;
          height: 68px;
          border-radius: 16px;
          display: flex;
          align-items: center;
          justify-content: center;
          font-weight: 700;
          font-size: 1.05rem;
          letter-spacing: 0.04em;
          color: #ffffff;
          box-shadow: 0 6px 18px rgba(0, 0, 0, 0.28);
        }}
        .meta {{
          flex: 1 1 auto;
          min-width: 0;
        }}
        .platform {{
          font-size: 0.8rem;
          text-transform: uppercase;
          letter-spacing: 0.08em;
          color: #9fb0c3;
          margin-bottom: 0.2rem;
        }}
        .handle {{
          font-size: 1.3rem;
          font-weight: 700;
          color: #f0f6fc;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }}
        .detail {{
          font-size: 0.98rem;
          color: #c5d1de;
          margin-top: 0.25rem;
        }}
        .right-group {{
          display: flex;
          align-items: center;
          gap: 0.75rem;
          flex: 0 0 auto;
        }}
        .cta-btn {{
          display: inline-block;
          padding: 0.65rem 1.3rem;
          border-radius: 10px;
          color: #ffffff !important;
          text-decoration: none;
          font-weight: 600;
          font-size: 0.95rem;
          white-space: nowrap;
          transition: filter 0.15s ease, transform 0.15s ease;
        }}
        .cta-btn:hover {{
          filter: brightness(1.1);
          transform: translateY(-1px);
        }}
        .nav-btn {{
          background: rgba(255, 255, 255, 0.07);
          color: #e6edf3;
          border: 1px solid rgba(230, 237, 243, 0.16);
          border-radius: 10px;
          width: 40px;
          height: 40px
