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
        "title": "Report Generator",
        "icon": ROOT / "reports_icon.png",
        "fallback": "📊",
        "page": "views/report.py",
    },
    {
        "slug": "bank_recons",
        "title": "Bank Reconciliator",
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
        "url": "https://www.facebook.com/",  # TODO: replace with your profile link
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
        "detail": "Send a direct message or email for inquiries",
        "cta_label": "Send Email",
        # mailto: links are blocked inside Streamlit's sandboxed iframe, so open Gmail's compose window instead
        "url": "https://mail.google.com/mail/?view=cm&fs=1&to=giftmghanga11@gmail.com&su=Inquiry%20from%20Finance%20Tools",
    },
    {
        "platform": "Streamlit",
        "badge": "ST",
        "accent": "#A855F7",
        "handle": "giftmghanga11-oss",
        "detail": "Explore Python automation to offer business solution",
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
    greeting = "Good morning"
elif hour < 17:
    greeting = "Good afternoon"
else:
    greeting = "Good evening"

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
        padding: 4.9rem {SIDE_PAD} 2rem {SIDE_PAD} !important;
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
        padding: 0.55rem {SIDE_PAD};
        display: flex;
        flex-direction: column;
        align-items: flex-start;
        gap: 0.1rem;
    }}
    .sticky-topbar h1 {{
        margin: 0;
        padding: 0;
        font-size: 1.25rem;
        line-height: 1.2;
        color: #f0f6fc;
    }}
    .sticky-topbar p {{
        margin: 0;
        color: #9fb0c3;
        font-size: 0.85rem;
    }}

    /* Grouped sections: matching faint rounded blocks.
       Targeted by container key, so only these boxes are styled. */
    .st-key-apps_box,
    .st-key-tools_box,
    .st-key-other_apps_box {{
        background: rgba(255, 255, 255, 0.035);
        border: 1px solid rgba(230, 237, 243, 0.08);
        border-radius: 20px;
        padding: 1rem 1.5rem 1.15rem 1.5rem;
        margin-bottom: 1rem;
    }}
    /* Full-width Contact Me block extending closer to the screen edges */
    .st-key-contact_box {{
        background: rgba(255, 255, 255, 0.035);
        border: 1px solid rgba(230, 237, 243, 0.08);
        border-radius: 20px;
        margin-left: -{SIDE_PAD};
        margin-right: -{SIDE_PAD};
        width: calc(100% + ({SIDE_PAD} * 2));
        padding: 1rem {SIDE_PAD} 1.05rem {SIDE_PAD};
        margin-bottom: 1rem;
    }}
    .st-key-contact_box [data-testid="stCustomComponentV1"],
    .st-key-contact_box iframe {{
        width: 100% !important;
        max-width: 100% !important;
    }}
    .section-heading {{
        margin: 0 0 0.75rem 0;
        font-size: 1.15rem;
        font-weight: 600;
        color: #f0f6fc;
    }}
    .icon-link {{
        display: flex;
        align-items: center;
        justify-content: center;
        width: 100%;
        margin-bottom: 0.45rem;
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
        width: auto;
        height: 92px;
        max-width: 100%;
        object-fit: contain;
        border: none !important;
        outline: none !important;
        box-shadow: none !important;
        border-radius: 14px;
    }}
    .icon-fallback {{
        display: flex;
        align-items: center;
        justify-content: center;
        height: 92px;
        font-size: 2.5rem;
    }}
    [data-testid="stPageLink"] a {{
        justify-content: center;
        font-weight: 600;
        font-size: 0.9rem;
        padding-top: 0.3rem;
        padding-bottom: 0.3rem;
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
# My Apps: single compact row so all icons + Contact Me fit on one screen
# ------------------------------------------------------------------
apps_box = st.container(key="apps_box")
with apps_box:
    st.markdown('<div class="section-heading">My Apps</div>', unsafe_allow_html=True)

    def app_card(app):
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

    cols = st.columns(len(APPS), gap="medium")
    for col, app in zip(cols, APPS):
        with col:
            app_card(app)

# ------------------------------------------------------------------
# Contact Section: auto-transitioning channel showcase
# ------------------------------------------------------------------
contact_box = st.container(key="contact_box")
with contact_box:
    st.markdown('<div class="section-heading">Contact Me</div>', unsafe_allow_html=True)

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
          border-radius: 16px;
          background: rgba(13, 27, 42, 0.72);
          border: 1px solid rgba(230, 237, 243, 0.12);
          padding: 1rem 1.75rem;
          overflow: hidden;
        }}
        .slide {{
          width: 100%;
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 1.5rem;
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
          gap: 1.15rem;
          min-width: 0;
        }}
        .badge {{
          flex: 0 0 auto;
          width: 54px;
          height: 54px;
          border-radius: 14px;
          display: flex;
          align-items: center;
          justify-content: center;
          font-weight: 700;
          font-size: 0.95rem;
          letter-spacing: 0.04em;
          color: #ffffff;
          box-shadow: 0 6px 18px rgba(0, 0, 0, 0.28);
        }}
        .meta {{
          flex: 1 1 auto;
          min-width: 0;
        }}
        .platform {{
          font-size: 0.75rem;
          text-transform: uppercase;
          letter-spacing: 0.08em;
          color: #9fb0c3;
          margin-bottom: 0.15rem;
        }}
        .handle {{
          font-size: 1.15rem;
          font-weight: 700;
          color: #f0f6fc;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }}
        .detail {{
          font-size: 0.9rem;
          color: #c5d1de;
          margin-top: 0.15rem;
        }}
        .right-group {{
          display: flex;
          align-items: center;
          gap: 0.65rem;
          flex: 0 0 auto;
        }}
        .cta-btn {{
          display: inline-block;
          padding: 0.55rem 1.15rem;
          border-radius: 10px;
          color: #ffffff !important;
          text-decoration: none;
          font-weight: 600;
          font-size: 0.9rem;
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
          width: 36px;
          height: 36px;
          cursor: pointer;
          font-size: 1rem;
        }}
        .nav-btn:hover {{
          background: rgba(255, 255, 255, 0.14);
        }}
        .footer-bar {{
          width: 100%;
          display: flex;
          align-items: center;
          justify-content: space-between;
          margin-top: 0.85rem;
          padding-top: 0.65rem;
          border-top: 1px solid rgba(230, 237, 243, 0.08);
        }}
        .dots {{
          display: flex;
          gap: 0.45rem;
          align-items: center;
        }}
        .dot {{
          width: 8px;
          height: 8px;
          border-radius: 999px;
          border: none;
          padding: 0;
          cursor: pointer;
          background: rgba(159, 176, 195, 0.35);
          transition: width 0.25s ease, background 0.25s ease;
        }}
        .dot.active {{
          width: 20px;
          background: #38bdf8;
        }}
        .counter {{
          font-size: 0.8rem;
          color: #9fb0c3;
        }}
        @media (max-width: 720px) {{
          .stage {{ padding: 1rem 1.1rem; }}
          .slide {{ flex-direction: column; align-items: flex-start; gap: 0.85rem; }}
          .right-group {{ width: 100%; justify-content: flex-start; }}
          .handle {{ white-space: normal; word-break: break-all; }}
        }}
      </style>
    </head>
    <body>
      <div class="stage" id="contact-stage">
        <div class="slide" id="contact-slide">
          <div class="left-group">
            <div class="badge" id="c-badge"></div>
            <div class="meta">
              <div class="platform" id="c-platform"></div>
              <div class="handle" id="c-handle"></div>
              <div class="detail" id="c-detail"></div>
            </div>
          </div>
          <div class="right-group">
            <button class="nav-btn" id="prev-btn" title="Previous">‹</button>
            <button class="nav-btn" id="next-btn" title="Next">›</button>
            <a class="cta-btn" id="c-cta" href="#" target="_blank" rel="noopener noreferrer"></a>
          </div>
        </div>
        <div class="footer-bar">
          <div class="dots" id="c-dots"></div>
          <div class="counter" id="c-counter"></div>
        </div>
      </div>

      <script>
        const channels = {channels_json};
        const INTERVAL_MS = 4000;
        let idx = 0;
        let paused = false;
        let timer = null;

        const slideEl = document.getElementById("contact-slide");
        const stageEl = document.getElementById("contact-stage");
        const badgeEl = document.getElementById("c-badge");
        const platformEl = document.getElementById("c-platform");
        const handleEl = document.getElementById("c-handle");
        const detailEl = document.getElementById("c-detail");
        const ctaEl = document.getElementById("c-cta");
        const dotsEl = document.getElementById("c-dots");
        const counterEl = document.getElementById("c-counter");

        function normalizeUrl(rawUrl) {{
          if (!rawUrl) return "#";
          if (/^(https?:\\/\\/|mailto:|tel:|sms:)/i.test(rawUrl)) {{
            return rawUrl;
          }}
          if (/^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$/.test(rawUrl)) {{
            return "mailto:" + rawUrl;
          }}
          return "https://" + rawUrl;
        }}

        function renderDots() {{
          dotsEl.innerHTML = "";
          channels.forEach((ch, i) => {{
            const b = document.createElement("button");
            b.className = "dot" + (i === idx ? " active" : "");
            b.title = ch.platform;
            b.onclick = () => goTo(i);
            dotsEl.appendChild(b);
          }});
        }}

        function applyContent(i) {{
          const ch = channels[i];
          badgeEl.textContent = ch.badge;
          badgeEl.style.background = ch.accent;
          platformEl.textContent = ch.platform;
          handleEl.textContent = ch.handle;
          detailEl.textContent = ch.detail;
          ctaEl.textContent = ch.cta_label;
          ctaEl.href = normalizeUrl(ch.url);
          ctaEl.style.background = ch.accent;
          counterEl.textContent = `${{i + 1}} / ${{channels.length}} · Auto-switching`;
          renderDots();
        }}

        function goTo(nextIdx) {{
          slideEl.classList.add("is-fading");
          setTimeout(() => {{
            idx = (nextIdx + channels.length) % channels.length;
            applyContent(idx);
            slideEl.classList.remove("is-fading");
          }}, 220);
        }}

        document.getElementById("prev-btn").onclick = () => goTo(idx - 1);
        document.getElementById("next-btn").onclick = () => goTo(idx + 1);

        stageEl.addEventListener("mouseenter", () => {{ paused = true; }});
        stageEl.addEventListener("mouseleave", () => {{ paused = false; }});

        applyContent(0);
        timer = setInterval(() => {{
          if (!paused) goTo(idx + 1);
        }}, INTERVAL_MS);
      </script>
    </body>
    </html>
    """
    components.html(carousel_html, height=185)

# ------------------------------------------------------------------
# Tools: two calculators and two KRA iTax checker links
# ------------------------------------------------------------------
KRA_ICON = ROOT / "kra_icon.png"
DISCOUNT_ICON = ROOT / "discount_icon.png"

TITLE_RGB = "204,255,0"   # electric lime
TITLE_BG = (
    f"linear-gradient(90deg, rgba({TITLE_RGB},0.08) 0%, "
    f"rgba({TITLE_RGB},0.20) 50%, rgba({TITLE_RGB},1) 100%)"
)
TITLE_FG = "#f0f6fc"      # light text, readable on the faded left side


def icon_title(icon_path: Path, alt: str, text: str) -> str:
    """Tool card title on a lime gradient strip, with an icon before it (if the image exists)."""
    img = ""
    if icon_path.exists():
        src = img_to_data_uri(str(icon_path))
        img = f'<img src="{src}" alt="{alt}" style="height:2rem;width:auto;border-radius:6px;" />'
    return (
        f'<div style="display:flex;align-items:center;gap:0.6rem;background:{TITLE_BG};'
        f'color:{TITLE_FG};padding:0.5rem 0.75rem;border-radius:10px;margin-bottom:0.4rem;">'
        f'{img}<strong>{text}</strong></div>'
    )


def kra_title(text: str) -> str:
    return icon_title(KRA_ICON, "KRA", text)


PIN_CHECKER_URL = "https://itax.kra.go.ke/KRA-Portal/pinChecker.htm?actionCode=loadPage&viewType=static"
INVOICE_CHECKER_URL = "https://itax.kra.go.ke/KRA-Portal/invoiceNumberChecker.htm?actionCode=loadPageInvoiceNumber"


def kes(x: float) -> str:
    return f"KES {x:,.2f}"


# A fragment, so typing in a calculator only refreshes this section
# (the contact carousel above does not restart).
@st.fragment
def tools_section():
    with st.container(key="tools_box"):
        st.markdown('<div class="section-heading">Tools</div>', unsafe_allow_html=True)

        with st.expander("Tax rates used by the calculators"):
            r1, r2 = st.columns(2)
            vat_pct = r1.number_input(
                "VAT rate (%)", min_value=0.0, max_value=100.0,
                value=16.0, step=0.5, key="tool_vat_pct",
            )
            wh_pct = r2.number_input(
                "Withholding VAT rate (%)", min_value=0.0, max_value=100.0,
                value=2.0, step=0.5, key="tool_wh_pct",
            )
        vat = vat_pct / 100
        wh = wh_pct / 100

        left, right = st.columns(2, gap="large")

        # ---------- 1. Withholding VAT calculator ----------
        with left:
            with st.container(border=True):
                st.markdown(kra_title("Withholding VAT calculator"), unsafe_allow_html=True)
                total = st.number_input(
                    "Total invoice amount (KES)", min_value=0.0, value=0.0,
                    step=1000.0, format="%.2f", key="wh_total",
                )
                incl = st.checkbox("Amount includes VAT", value=True, key="wh_incl")

                taxable = total / (1 + vat) if incl else total
                vat_amt = taxable * vat
                gross = taxable + vat_amt
                wh_amt = taxable * wh
                pays = gross - wh_amt

                st.metric("Withholding VAT", kes(wh_amt))
                st.metric("Amount the customer will pay", kes(pays))
                st.caption(
                    f"Taxable value {kes(taxable)} · VAT {kes(vat_amt)} · "
                    f"Invoice total {kes(gross)}. Withheld at {wh_pct:g}% of the taxable value, "
                    "when the customer is an appointed withholding VAT agent."
                )

        # ---------- 2. Discount and VAT calculator ----------
        with right:
            with st.container(border=True):
                st.markdown(
                    icon_title(DISCOUNT_ICON, "Discount", "Discount calculator"),
                    unsafe_allow_html=True,
                )
                mode = st.radio(
                    "Direction",
                    [
                        "Down: discount % → amount less % discount",
                        "Up: Amount less discount (Ksh) → discount %",
                    ],
                    horizontal=True,
                    label_visibility="collapsed",
                    key="disc_mode",
                )

                if mode.startswith("Down"):
                    inv = st.number_input(
                        "Total invoice amount (KES)",
                        min_value=0.0,
                        value=0.0,
                        step=1000.0,
                        format="%.2f",
                        key="disc_total",
                    )
                    disc_pct = st.number_input(
                        "Discount (%)",
                        min_value=0.0,
                        max_value=100.0,
                        value=0.0,
                        step=0.5,
                        key="disc_pct",
                    )
                    incl_vat = st.checkbox(
                        "Invoice amount includes VAT",
                        value=True,
                        key="disc_down_incl_vat",
                    )

                    d = disc_pct / 100.0
                    disc_amt = inv * d
                    customer_pays = max(0.0, inv - disc_amt)

                    if incl_vat:
                        net = customer_pays / (1.0 + vat) if (1.0 + vat) else customer_pays
                        vat_amt = customer_pays - net
                    else:
                        net = customer_pays
                        vat_amt = net * vat
                        customer_pays = net + vat_amt

                    st.metric("Amount the customer will pay", kes(customer_pays))
                    st.caption(
                        f"Discount {kes(disc_amt)} · Net (less tax) {kes(net)} · "
                        f"VAT ({vat_pct:g}%) {kes(vat_amt)}"
                    )
                else:
                    inv = st.number_input(
                        "Total invoice amount (KES)",
                        min_value=0.0,
                        value=0.0,
                        step=1000.0,
                        format="%.2f",
                        key="disc_up_inv",
                    )
                    customer_pays = st.number_input(
                        "Amount customer wants to pay (KES)",
                        min_value=0.0,
                        value=0.0,
                        step=1000.0,
                        format="%.2f",
                        key="disc_up_pays",
                    )
                    incl_vat = st.checkbox(
                        "Invoice amount includes VAT",
                        value=True,
                        key="disc_up_incl_vat",
                    )

                    if inv > 0:
                        disc_amt = inv - customer_pays
                        implied_disc_pct = (disc_amt / inv) * 100.0
                    else:
                        disc_amt = 0.0
                        implied_disc_pct = 0.0

                    if incl_vat:
                        net_paid = customer_pays / (1.0 + vat) if (1.0 + vat) else customer_pays
                        vat_paid = customer_pays - net_paid
                    else:
                        net_paid = customer_pays
                        vat_paid = net_paid * vat

                    st.metric("Discount (%)", f"{implied_disc_pct:,.2f}%")
                    st.caption(
                        f"Discount amount {kes(disc_amt)} · Paid net (less tax) {kes(net_paid)} · "
                        f"Paid VAT ({vat_pct:g}%) {kes(vat_paid)}"
                    )

        # ---------- 3 and 4. KRA iTax checkers ----------
        c1, c2 = st.columns(2, gap="large")
        with c1:
            with st.container(border=True):
                st.markdown(kra_title("KRA PIN checker"), unsafe_allow_html=True)
                st.caption("Check a customer's or supplier's PIN on the KRA iTax portal.")
                st.link_button(
                    "Open PIN checker", PIN_CHECKER_URL,
                    icon=":material/badge:", use_container_width=True,
                )
        with c2:
            with st.container(border=True):
                st.markdown(kra_title("KRA invoice number checker"), unsafe_allow_html=True)
                st.caption("Verify an invoice number on the KRA iTax portal.")
                st.link_button(
                    "Open invoice number checker", INVOICE_CHECKER_URL,
                    icon=":material/receipt_long:", use_container_width=True,
                )


tools_section()


# ------------------------------------------------------------------
# Gift's other apps (external links, open in a new tab)
# ------------------------------------------------------------------
OTHER_APPS = [
    {
        "title": "MyOdoo ERP",
        "icon": ROOT / "erp_icon.png",   # optional: add this image to use it instead of the emoji
        "fallback": "🧾",
        "url": "https://gifts-erp-yccguqzfw3ns4qcdduufly.streamlit.app",
    },
    # To add another app later, copy the block above and change the values.
]


def other_apps_html() -> str:
    items = []
    for app in OTHER_APPS:
        if app["icon"].exists():
            src = img_to_data_uri(str(app["icon"]))
            inner = f'<img src="{src}" alt="{app["title"]}" />'
        else:
            inner = f'<span class="oa-fallback">{app["fallback"]}</span>'
        items.append(
            f'<a class="oa-link" href="{app["url"]}" target="_blank" '
            f'rel="noopener noreferrer" title="{app["title"]}">{inner}</a>'
        )
    return '<div class="oa-row">' + "".join(items) + "</div>"


st.markdown(
    """
    <style>
    /* Other apps: small badges in a row, a different look from the big My Apps icons */
    .oa-row { display: flex; flex-wrap: wrap; gap: 1.25rem; margin-top: -0.5rem; }
    .oa-link {
        display: inline-flex; align-items: center; justify-content: center;
        height: 72px; border-radius: 18px;
        border: 2px solid rgba(0, 214, 57, 0.65);
        box-shadow: 0 0 0 5px rgba(0, 214, 57, 0.12);
        background: #000; overflow: hidden; text-decoration: none !important;
        transition: transform 0.18s ease, box-shadow 0.18s ease;
    }
    .oa-link:hover {
        transform: scale(1.06);
        box-shadow: 0 0 0 5px rgba(0, 214, 57, 0.22), 0 0 22px rgba(0, 214, 57, 0.55);
    }
    .oa-link img { height: 100%; width: auto; display: block; }
    .oa-fallback { font-size: 2.2rem; padding: 0 1.2rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

other_apps_box = st.container(key="other_apps_box")
with other_apps_box:
    st.markdown('<div class="section-heading">Gift\'s Other Apps</div>', unsafe_allow_html=True)
    st.markdown(other_apps_html(), unsafe_allow_html=True)
