"""
app.py — Zippto Night Owl BI dashboard
Reads outputs/ written by analysis.py. Falls back to verified handbook values
if outputs/ is missing, so the live link never breaks.

Run: streamlit run app.py
"""

import json
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl · BI",
                   page_icon="🌙", layout="wide")

# ══════════════════════════════════════════════════════════════
#  PALETTE
# ══════════════════════════════════════════════════════════════
BG, PANEL, PANEL2, BORDER = "#070B16", "#121A30", "#1A2440", "#2A3557"
WHITE, MUTED, DIM = "#F4F6FF", "#A8B2D0", "#6F7C9E"
PURPLE, BLUE, GREEN, RED, AMBER = "#9B7BFF", "#65B8FF", "#35D6A0", "#FF718B", "#FFC46B"
CITY_COLORS = {"Bengaluru": GREEN, "Mumbai": BLUE, "Hyderabad": RED, "Gurugram": AMBER}
ALL_CITIES  = ["Bengaluru", "Mumbai", "Hyderabad", "Gurugram"]

# ══════════════════════════════════════════════════════════════
#  CSS — static cards, no hover-lift
# ══════════════════════════════════════════════════════════════
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;700&display=swap');
html, body, [class*="css"] {{ font-family:'DM Sans',sans-serif; }}
.stApp {{
  background:
    radial-gradient(ellipse 80% 50% at 10% 0%, #2b1d5e 0%, transparent 45%),
    radial-gradient(ellipse 70% 50% at 95% 8%, #0f3a52 0%, transparent 42%),
    {BG};
  color:{WHITE};
}}
[data-testid="stHeader"] {{ background:transparent; }}
.block-container {{ padding-top:1.2rem; max-width:1500px; }}

[data-testid="stSidebar"] {{ background:linear-gradient(180deg,#0A0F1F,#0D1428);
  border-right:1px solid {BORDER}; }}
[data-testid="stSidebar"] * {{ color:{WHITE}; }}
[data-testid="stSidebar"] [role="radiogroup"] label {{
  padding:8px 12px; border-radius:10px; margin:2px 0; border:1px solid transparent;
  font-size:13px;
}}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {{
  background:linear-gradient(90deg,#3a2a78,#2a2358); border:1px solid #6d54ad;
}}
h1,h2,h3 {{ color:{WHITE}!important; letter-spacing:-.4px;
  font-family:'Space Grotesk',sans-serif; }}

.hero {{ padding:24px 28px; border-radius:18px;
  background:linear-gradient(115deg,#4a24a0,#2f2268 48%,#15405e);
  border:1px solid #6a58a3; box-shadow:0 14px 40px #00000066;
  margin:4px 0 16px; }}
.eyebrow {{ font-size:10px; font-weight:800; letter-spacing:1.8px; color:#d9cfff; }}
.hero-title {{ font-family:'Space Grotesk'; font-size:28px; font-weight:700;
  color:#fff; margin:8px 0; line-height:1.2; }}
.hero-sub {{ font-size:13px; color:#dfe4ff; margin:0; }}

.kpi {{ background:linear-gradient(150deg,{PANEL2},{PANEL});
  border:1px solid {BORDER}; border-top:3px solid {PURPLE};
  border-radius:14px; padding:15px; min-height:108px; }}
.kpi-label {{ font-size:10px; color:{MUTED}; font-weight:700; letter-spacing:.6px; }}
.kpi-value {{ font-family:'Space Grotesk'; font-size:25px; color:{WHITE};
  font-weight:700; margin-top:8px; }}
.kpi-help {{ font-size:10px; color:{DIM}; margin-top:5px; }}

.qchip {{ display:inline-block; padding:4px 11px; margin:0 6px 10px 0;
  background:#1c2748; border:1px solid #3d4a75; border-radius:999px;
  font-size:10px; font-weight:800; color:#b9c4ff; letter-spacing:.8px; }}

.insight {{ background:#171e39; border:1px solid #343d67;
  border-left:4px solid {PURPLE}; border-radius:10px; padding:12px 15px;
  margin:8px 0 14px; color:#e9eaff; font-size:13px; line-height:1.55; }}
.caption-note {{ color:{MUTED}; font-size:11.5px; margin:2px 0 14px 4px;
  font-style:italic; }}
.verdict {{ background:#331c30; border:1px solid #75405c; border-radius:13px;
  padding:15px 17px; margin:8px 0 16px; }}
.verdict-title {{ font-size:10px; color:#ff9caf; font-weight:800;
  letter-spacing:1.5px; margin-bottom:5px; }}
.verdict-body {{ font-size:14px; color:{WHITE}; line-height:1.55; }}

.kicker {{ font-size:10px; color:{PURPLE}; font-weight:800;
  letter-spacing:1.6px; margin-top:8px; }}

.small-card {{ background:{PANEL}; border:1px solid {BORDER};
  border-radius:12px; padding:13px; min-height:84px; margin-bottom:8px; }}
.small-label {{ font-size:10px; color:{MUTED}; font-weight:700; letter-spacing:.5px; }}
.small-value {{ font-family:'Space Grotesk'; font-size:20px; color:{WHITE};
  font-weight:700; margin-top:6px; }}

.decision {{ background:{PANEL}; border:1px solid {BORDER};
  border-radius:14px; padding:15px 17px; margin-bottom:9px; }}

.brand-card {{ background:linear-gradient(135deg,#4a24a0,#1f3a63);
  border:1px solid #6a58a3; border-radius:14px; padding:15px;
  margin-bottom:12px; box-shadow:0 8px 24px #00000055; }}
.brand-title {{ font-family:'Space Grotesk'; font-size:19px; font-weight:700; color:#fff; }}
.brand-sub {{ font-size:9.5px; color:#cdc4ff; letter-spacing:1.4px;
  font-weight:700; margin-top:3px; }}
.loss-pill {{ display:inline-block; margin-top:9px; padding:4px 10px;
  background:#3a1522; border:1px solid #7a3550; border-radius:999px;
  font-size:11px; font-weight:800; color:#ff9caf; }}
.chip {{ display:inline-block; padding:4px 9px; margin:2px 3px 2px 0;
  background:#141c33; border:1px solid {BORDER}; border-radius:8px;
  font-size:10px; color:{MUTED}; font-weight:600; }}

div[data-testid="stPlotlyChart"] {{ background:{PANEL}; border:1px solid {BORDER};
  border-radius:14px; padding:4px; }}
div[data-testid="stDataFrame"] {{ border:1px solid {BORDER};
  border-radius:12px; overflow:hidden; }}
.stDownloadButton button {{ background:#1c2748!important;
  border:1px solid {BORDER}!important; color:{WHITE}!important;
  border-radius:10px!important; font-weight:600!important; }}
.footer {{ color:{DIM}; font-size:10px; text-align:center; padding:18px; }}
</style>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════
#  DATA LOADING
# ══════════════════════════════════════════════════════════════
OUT = Path(__file__).parent / "outputs"

FALLBACK_CITY = pd.DataFrame({
    "city": ["Bengaluru", "Mumbai", "Hyderabad", "Gurugram"],
    "night_orders": [10070, 8973, 5061, 5239],
    "contribution_per_order": [-4.69, -12.34, -54.67, -53.49],
    "actual_orders_per_store_night": [44.95, 40.06, 22.59, 23.39],
    "breakeven_orders_per_store_night": [49.51, 51.08, 48.81, 51.30],
    "extra_orders_needed": [4.56, 11.02, 26.22, 27.91],
    "order_share_pct": [34.32, 30.58, 17.25, 17.86],
    "store_cost": [515200, 515200, 515200, 515200],
    "total_contribution": [-47228.3, -110726.8, -276675.9, -280234.1],
    "variable_contribution": [467971.7, 404473.2, 238524.1, 234965.9],
})
FALLBACK_CITY["Estimated total CM (₹)"] = FALLBACK_CITY["total_contribution"]

FALLBACK_HOURLY = pd.DataFrame({
    "hour": [0, 1, 2, 3],
    "total_orders": [12281, 8796, 5303, 2963],
    "average_delivery_time": [12.48, 12.54, 12.59, 12.46],
    "average_on_time": [80.93, 80.12, 79.37, 80.02],
    "average_contribution": [45.92, 45.63, 46.17, 45.82],
})
FALLBACK_DELIVERY = pd.DataFrame({
    "is_night": ["Day", "Night"],
    "total_orders": [144383, 29343],
    "average_delivery_time": [9.12, 12.51],
    "average_promised_time": [10.0, 15.0],
})
FALLBACK_DISCOUNT = pd.DataFrame({
    "discount_group": ["Discounted", "No Discount"],
    "total_orders": [5317, 24026],
    "average_order_value": [472.33, 475.68],
    "average_discount": [59.82, 0.0],
    "average_contribution": [34.86, 48.30],
})
FALLBACK_REPEAT = pd.DataFrame({
    "customer_type": ["Used Discount", "No Discount"],
    "customers": [4056, 4912],
    "repeat_customers": [3824, 3863],
    "repeat_rate": [94.28, 78.64],
})
FALLBACK_EXP = pd.DataFrame({
    "experiment_group": ["control", "free_delivery"],
    "assigned_users": [20902, 21098],
    "total_night_orders": [13589, 15754],
    "orders_per_user": [0.650129, 0.746706],
})
FALLBACK_ANSWERS = pd.DataFrame([
    {"Q": "Q1",  "Metric": "Total delivered orders", "Answer": "316,981"},
    {"Q": "Q2",  "Metric": "Net GMV by city since launch",
     "Answer": "Bengaluru ₹3.21 Cr; Mumbai ₹2.92 Cr; Gurugram ₹1.70 Cr; Hyderabad ₹1.68 Cr"},
    {"Q": "Q3",  "Metric": "Night share since launch", "Answer": "16.89%"},
    {"Q": "Q4",  "Metric": "Night vs day AOV", "Answer": "₹475.08 vs ₹575.30"},
    {"Q": "Q5",  "Metric": "On-time % (night vs day)",
     "Answer": "80.31% vs 66.58% (promise 15 vs 10 min)"},
    {"Q": "Q6",  "Metric": "Contribution/order (night vs day)",
     "Answer": "−₹24.36 vs +₹94.88"},
    {"Q": "Q7",  "Metric": "Worst city by CM/order",
     "Answer": "Hyderabad −₹54.67/order"},
    {"Q": "Q8",  "Metric": "Night repeat rate",
     "Answer": "85.72% (7,687/8,968)"},
    {"Q": "Q9",  "Metric": "Refund rate (night vs day)",
     "Answer": "2.72% vs 1.81%"},
    {"Q": "Q10", "Metric": "Duplicate transaction rows removed",
     "Answer": "3,685 (after test rows excluded)"},
    {"Q": "Q11", "Metric": "Rows with UTC timestamps", "Answer": "102,224"},
    {"Q": "Q12", "Metric": "Free-delivery lift (orders/user)",
     "Answer": "+14.85%"},
])
FALLBACK_HEADLINE = {
    "q1": 316981, "q3": 16.89, "q4_night": 475.08, "q4_day": 575.30,
    "q5_night": 80.31, "q5_day": 66.58, "q6_night": -24.36, "q6_day": 94.88,
    "q7_worst_city": "Hyderabad", "q7_worst_cm": -54.67,
    "q8": 85.72, "q8_active": 8968, "q8_repeat": 7687,
    "q9_night": 2.72, "q9_day": 1.81, "q10": 3685, "q11": 102224,
    "q12_lift": 14.85, "night_orders": 29343,
    "night_loss": -714759.0, "night_fixed_total": 2060800.0,
    "stores": 16, "nights": 56,
}


def _read(name, fallback):
    p = OUT / name
    return pd.read_csv(p) if p.exists() else fallback.copy()

@st.cache_data
def load_data():
    hp = OUT / "headline.json"
    headline = json.load(open(hp)) if hp.exists() else FALLBACK_HEADLINE
    source = "outputs/" if (OUT / "answers.csv").exists() else "verified fallback"
    return {
        "city":     _read("city_cm.csv",       FALLBACK_CITY),
        "hourly":   _read("hourly_night.csv",  FALLBACK_HOURLY),
        "delivery": _read("night_vs_day.csv",  FALLBACK_DELIVERY),
        "discount": _read("discount_analysis.csv", FALLBACK_DISCOUNT),
        "repeat":   _read("repeat_analysis.csv",   FALLBACK_REPEAT),
        "exp":      _read("experiment_results.csv", FALLBACK_EXP),
        "answers":  _read("answers.csv",       FALLBACK_ANSWERS),
        "headline": headline,
        "source":   source,
    }

D = load_data()
city      = D["city"].copy()
city      = city.rename(columns={"contribution_per_order": "CM/order (₹)",
                                 "actual_orders_per_store_night": "Actual orders/store/night",
                                 "breakeven_orders_per_store_night": "Break-even orders/store/night",
                                 "extra_orders_needed": "Extra orders needed",
                                 "order_share_pct": "Order share (%)",
                                 "night_orders": "Night orders",
                                 "total_contribution": "total_contribution"})
city["City"] = city["city"]
city = city.sort_values("CM/order (₹)")

# ══════════════════════════════════════════════════════════════
#  COMPONENTS
# ══════════════════════════════════════════════════════════════
def hero(title, subtitle, section):
    st.markdown(
        f'<div class="hero"><div class="eyebrow">🌙 ZIP​PTO NIGHT OWL &nbsp;/&nbsp; {section}</div>'
        f'<div class="hero-title">{title}</div><p class="hero-sub">{subtitle}</p></div>',
        unsafe_allow_html=True,
    )

def qchip(qs):
    st.markdown(f'<div class="qchip">ANSWERS {qs}</div>', unsafe_allow_html=True)

def why(text):
    """One-line explanation of why this page exists — for walkthrough prep."""
    st.markdown(
        f'<div style="font-size:12px;color:#a8b2d0;background:#0f1525;'
        f'border:1px dashed #2a3557;border-radius:8px;padding:9px 13px;'
        f'margin:0 0 14px 0"><b style="color:#9B7BFF">WHY THIS PAGE:</b> {text}</div>',
        unsafe_allow_html=True,
    )

def kpis(items):
    cols = st.columns(len(items))
    for col, (label, value, help_text, color) in zip(cols, items):
        with col:
            st.markdown(
                f'<div class="kpi" style="border-top-color:{color}">'
                f'<div class="kpi-label">{label}</div>'
                f'<div class="kpi-value">{value}</div>'
                f'<div class="kpi-help">{help_text}</div></div>',
                unsafe_allow_html=True,
            )

def insight(msg):
    st.markdown(f'<div class="insight">💡 &nbsp;{msg}</div>', unsafe_allow_html=True)

def shows(msg):
    st.markdown(f'<div class="caption-note">What this shows: {msg}</div>',
                unsafe_allow_html=True)

def verdict(msg, title="BUSINESS TAKEAWAY"):
    st.markdown(
        f'<div class="verdict"><div class="verdict-title">{title}</div>'
        f'<div class="verdict-body">{msg}</div></div>',
        unsafe_allow_html=True,
    )

def section(title, subtitle=None):
    st.markdown('<div class="kicker">ANALYSIS</div>', unsafe_allow_html=True)
    st.subheader(title)
    if subtitle:
        st.caption(subtitle)

# Clean plotly config — no toolbar, no box-zoom, no scroll-zoom
PLOTLY_CONFIG = {
    "displayModeBar": False,
    "displaylogo": False,
    "modeBarButtonsToRemove": [
        "zoom", "pan", "select", "lasso", "zoomIn", "zoomOut",
        "autoScale", "resetScale", "toImage",
    ],
    "scrollZoom": False,
    "doubleClick": False,
}

def layout(fig, height=350):
    fig.update_layout(
        template="plotly_dark", height=height,
        paper_bgcolor=PANEL, plot_bgcolor=PANEL,
        font=dict(family="DM Sans", color=WHITE, size=12),
        margin=dict(l=18, r=18, t=52, b=25),
        title=dict(font=dict(size=15, color=WHITE), x=.03),
        legend=dict(orientation="h", y=-.22),
        hoverlabel=dict(bgcolor="#fff", font_color="#111827", font_size=12),
        dragmode=False,
    )
    fig.update_xaxes(showgrid=False, zerolinecolor=BORDER, fixedrange=True)
    fig.update_yaxes(showgrid=True, gridcolor="rgba(148,163,184,.12)",
                     zerolinecolor=BORDER, fixedrange=True)
    st.plotly_chart(fig, width="stretch", theme=None, config=PLOTLY_CONFIG)

def bars(labels, values, title, colors=None, fmt=",.2f", suffix="", hover_note=""):
    colors = colors or [PURPLE] * len(labels)
    fig = go.Figure(go.Bar(
        x=labels, y=values, marker_color=colors,
        text=[format(v, fmt) + suffix for v in values],
        textposition="outside", textfont=dict(color=WHITE, size=11),
        hovertemplate=f"<b>%{{x}}</b><br>%{{y:{fmt}}}{suffix}<br>{hover_note}<extra></extra>",
    ))
    fig.update_layout(title=title, showlegend=False)
    layout(fig)

def donut(labels, values, title, colors):
    fig = go.Figure(go.Pie(
        labels=labels, values=values, hole=.68,
        marker=dict(colors=colors, line=dict(color=PANEL, width=3)),
        textinfo="label+percent", textfont=dict(color=WHITE, size=11),
        hovertemplate="<b>%{label}</b><br>%{value:,}<br>%{percent}<extra></extra>",
    ))
    fig.update_layout(title=title, showlegend=False)
    layout(fig)

def table(df, name):
    st.dataframe(df, width="stretch", hide_index=True)
    st.download_button(
        "⬇ Download table as CSV",
        df.to_csv(index=False).encode("utf-8"),
        file_name=f"{name}.csv", mime="text/csv", key=f"csv_{name}",
    )


# ══════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════

h = D["headline"]

PAGES = [
    "① 📊 Executive Overview",
    "② 🏙️ City Performance",
    "② 🌗 Night vs Day",
    "② 🕒 Hourly Operations",
    "② 🏪 Store Profitability",
    "③ 👥 Customer Intelligence",
    "③ 🏷️ Discounts & Refunds",
    "③ 🧪 Free-delivery Experiment",
    "④ 🎯 CFO Strategy",
]

with st.sidebar:
    st.markdown(
        f'<div class="brand-card">'
        f'<div class="brand-title">🌙 ZIP​PTO</div>'
        f'<div class="brand-sub">NIGHT OWL · BUSINESS INTELLIGENCE</div>'
        f'<div class="loss-pill">▲ Night loss ≈ ₹{abs(h["night_loss"])/100000:.2f} lakh</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    st.markdown("**NAVIGATION**")
    st.markdown(
        '<div style="font-size:10px;color:#8a96b8;line-height:1.7;margin-bottom:8px">'
        '<b style="color:#35D6A0">① START HERE</b> &nbsp;→&nbsp; Executive Overview<br>'
        '<b style="color:#65B8FF">② PERFORMANCE</b> &nbsp;→&nbsp; City · Night vs Day · Hourly · Store<br>'
        '<b style="color:#9B7BFF">③ CUSTOMERS</b> &nbsp;→&nbsp; Repeat · Discounts · Experiment<br>'
        '<b style="color:#FFC46B">④ DECISION</b> &nbsp;→&nbsp; CFO Strategy'
        '</div>',
        unsafe_allow_html=True,
    )

    page = st.radio(
        "Choose a dashboard page",
        PAGES,
        index=0,
        label_visibility="collapsed",
        key="main_navigation",
    )

    st.markdown("---")

    selected_cities = st.multiselect(
        "🎯 City filter",
        ALL_CITIES,
        default=ALL_CITIES,
        help="Applies to City Performance and Store Profitability.",
    )

    if not selected_cities:
        selected_cities = ALL_CITIES

    st.markdown("---")
    st.markdown("**⚡ QUICK VERDICT**")

    st.markdown(
        f'<div class="small-card" style="border-left:4px solid {GREEN}">'
        f'<div class="small-label">BENGALURU</div>'
        f'<div style="font-size:13px;font-weight:700;color:{GREEN}">Continue &amp; fix</div></div>'
        f'<div class="small-card" style="border-left:4px solid {BLUE}">'
        f'<div class="small-label">MUMBAI</div>'
        f'<div style="font-size:13px;font-weight:700;color:{BLUE}">Continue with targets</div></div>'
        f'<div class="small-card" style="border-left:4px solid {RED}">'
        f'<div class="small-label">HYDERABAD</div>'
        f'<div style="font-size:13px;font-weight:700;color:{RED}">Pause / test fewer stores</div></div>'
        f'<div class="small-card" style="border-left:4px solid {AMBER}">'
        f'<div class="small-label">GURUGRAM</div>'
        f'<div style="font-size:13px;font-weight:700;color:{AMBER}">Pause / test fewer stores</div></div>',
        unsafe_allow_html=True,
    )

    st.markdown("---")
    st.markdown("**📦 SNAPSHOT**")
    st.markdown(
        '<span class="chip">📅 Launch 28 Sep 2026</span>'
        '<span class="chip">🌙 12 AM–3:59 AM</span>'
        '<span class="chip">📦 316,981 orders</span>'
        '<span class="chip">🐍 Pandas · Plotly</span>',
        unsafe_allow_html=True,
    )
    st.caption(f"Data source: {D['source']}")

    st.markdown("---")
    if st.button("🔄 Reload data", width="stretch"):
        st.cache_data.clear()
        st.rerun()

# ══════════════════════════════════════════════════════════════
#  PAGE 1 — EXECUTIVE OVERVIEW
# ══════════════════════════════════════════════════════════════
if "Executive" in page:
    hero("Are late-night orders making or losing money?",
         "A financial and operational view of Zippto's late-night delivery business.",
         "EXECUTIVE OVERVIEW")
    qchip("Q1 · Q3 · Q6 · Q7")
    why("Answers the main question: is night delivery profitable? Opens with the "
        "12-question answer table and city-level contribution.")
    kpis([
        ("DELIVERED ORDERS", f"{h['q1']:,}", "All 16 weeks", BLUE),
        ("NIGHT ORDERS", f"{h['night_orders']:,}", "Since launch", PURPLE),
        ("NIGHT CM / ORDER", f"−₹{abs(h['q6_night']):.2f}", "After store cost", RED),
        ("DAY CM / ORDER", f"+₹{h['q6_day']:.2f}", "After variable cost", GREEN),
    ])
    verdict("Night delivery is loss-making overall. Bengaluru and Mumbai are closer to "
            "break-even; Hyderabad and Gurugram need restructuring.")

    section("The 12 challenge answers")
    shows("Every question, with the answer computed by analysis.py. "
          "Full detail and queries are in the report.")
    table(D["answers"], "answers_12_questions")

    section("Why does the night business lose money?")
    a, b = st.columns(2)
    with a:
        bars(city["City"], city["CM/order (₹)"], "Contribution per night order (₹)",
             [CITY_COLORS[c] for c in city["City"]], ".2f", " ₹",
             hover_note="Negative = losing money per order")
        shows("All four cities lose money per night order. Bengaluru is closest "
              "to break-even; Hyderabad is worst.")
    with b:
        donut(city["City"], city["Night orders"], "Night order mix",
              [CITY_COLORS[c] for c in city["City"]])
        shows("Bengaluru and Mumbai generate about 65% of night orders.")

    section("Night vs day: unit economics")
    kpis([
        ("NIGHT AOV", f"₹{h['q4_night']:.2f}", "Basket", PURPLE),
        ("DAY AOV", f"₹{h['q4_day']:.2f}", "Basket", BLUE),
        ("NIGHT ON-TIME", f"{h['q5_night']:.2f}%", "Promise 15 min", AMBER),
        ("DAY ON-TIME", f"{h['q5_day']:.2f}%", "Promise 10 min", GREEN),
    ])
    insight("Night baskets are smaller and delivery is slower (12.51 vs 9.12 min), "
            "but on-time % is higher because the night promise is 15 min vs 10 min. "
            "Do not read on-time % as 'faster'.")

# ══════════════════════════════════════════════════════════════
#  PAGE 2 — CITY PERFORMANCE
# ══════════════════════════════════════════════════════════════
elif "City Performance" in page:
    hero("The night business is not equal across cities",
         "Compare demand, contribution and the gap to break-even.",
         "CITY PERFORMANCE")
    qchip("Q2 · Q7")
    why("Shows why the answer differs by city — Hyderabad and Gurugram drive ~78% "
        "of the loss. This is where the 'continue vs restructure' call is made.")
    c = city[city["City"].isin(selected_cities)] if selected_cities else city

    kpis([
        ("NIGHT ORDERS", f"{int(c['Night orders'].sum()):,}", f"{len(c)} cities", BLUE),
        ("CLOSEST TO BREAK-EVEN", c.loc[c["CM/order (₹)"].idxmax(), "City"],
         f"₹{c['CM/order (₹)'].max():.2f}/order", GREEN),
        ("WORST PER ORDER", c.loc[c["CM/order (₹)"].idxmin(), "City"],
         f"−₹{abs(c['CM/order (₹)'].min()):.2f}/order", RED),
        ("TOTAL NIGHT LOSS", f"₹{abs(c['total_contribution'].sum())/100000:.2f} L",
         "Selected cities", PURPLE),
    ])

    a, b = st.columns(2)
    with a:
        bars(c["City"], c["Night orders"], "Night order volume",
             [CITY_COLORS[x] for x in c["City"]], ",.0f",
             hover_note="Orders since launch")
        shows("Bengaluru and Mumbai together account for about 65% of night orders.")
    with b:
        bars(c["City"], c["CM/order (₹)"], "Contribution per night order (₹)",
             [CITY_COLORS[x] for x in c["City"]], ".2f", " ₹",
             hover_note="Negative = losing money per order")
        shows("Bengaluru is closest to break-even; Hyderabad is worst per order.")

    fig = go.Figure(go.Bar(
        x=c["City"], y=c["total_contribution"] / 100000,
        marker_color=[CITY_COLORS[x] for x in c["City"]],
        text=[f"−₹{abs(v)/100000:.2f}L" for v in c["total_contribution"]],
        textposition="outside", textfont=dict(color=WHITE),
        hovertemplate="<b>%{x}</b><br>₹%{y:.2f} lakh<extra></extra>",
    ))
    fig.update_layout(title="Estimated total night contribution by city (₹ lakh)")
    layout(fig)
    shows("Hyderabad and Gurugram together cause about 78% of the total night loss.")

    table(
        c[["City", "Night orders", "Order share (%)", "CM/order (₹)",
           "Actual orders/store/night", "Break-even orders/store/night",
           "Extra orders needed"]].round(2),
        "city_performance",
    )
    verdict("Continue Bengaluru and Mumbai with targets; pilot a smaller night footprint "
            "in Hyderabad and Gurugram rather than shutting everything down.")

# ══════════════════════════════════════════════════════════════
#  PAGE 3 — NIGHT VS DAY
# ══════════════════════════════════════════════════════════════
elif "Night vs Day" in page:
    hero("Night orders behave differently from day orders",
         "Basket size, delivery speed, refunds and contribution — side by side.",
         "NIGHT VS DAY")
    qchip("Q4 · Q5 · Q9")
    why("Explains what is different about night operations: smaller basket, slower "
        "delivery, higher refunds. Critical caveat: on-time % is not faster delivery.")
    kpis([
        ("NIGHT AOV", f"₹{h['q4_night']:.2f}", "Average order value", PURPLE),
        ("DAY AOV", f"₹{h['q4_day']:.2f}", "About ₹100 higher", BLUE),
        ("NIGHT REFUND", f"{h['q9_night']:.2f}%", "Higher than day", RED),
        ("DAY REFUND", f"{h['q9_day']:.2f}%", "Lower", GREEN),
    ])

    section("Side-by-side")
    for label, n, d, unit in [
        ("Average order value (₹)", h["q4_night"], h["q4_day"], " ₹"),
        ("On-time rate (%)", h["q5_night"], h["q5_day"], "%"),
        ("Refund rate (%)", h["q9_night"], h["q9_day"], "%"),
        ("Contribution/order (₹)", h["q6_night"], h["q6_day"], " ₹"),
    ]:
        st.markdown(f"**{label}**")
        a, b = st.columns(2)
        with a:
            st.markdown(
                f'<div class="small-card" style="border-left:4px solid {PURPLE}">'
                f'<div class="small-label">🌙 NIGHT</div>'
                f'<div class="small-value">{n:.2f}{unit}</div></div>',
                unsafe_allow_html=True)
        with b:
            st.markdown(
                f'<div class="small-card" style="border-left:4px solid {BLUE}">'
                f'<div class="small-label">☀️ DAY</div>'
                f'<div class="small-value">{d:.2f}{unit}</div></div>',
                unsafe_allow_html=True)

    a, b = st.columns(2)
    with a:
        bars(["Night", "Day"], [h["q4_night"], h["q4_day"]],
             "Average order value (₹)", [PURPLE, BLUE], ".2f", " ₹",
             hover_note="Basket size")
        shows("Night baskets are about ₹100 smaller.")
    with b:
        bars(["Night", "Day"], [h["q5_night"], h["q5_day"]],
             "On-time rate (%)", [AMBER, GREEN], ".2f", "%",
             hover_note="Against the promise window")
        shows("Night on-time is higher, but the night promise is 15 min vs 10 min.")

    insight("Night delivery is slower on average (12.51 vs 9.12 minutes). "
            "The higher on-time % comes from a longer promise window, "
            "not faster delivery.")
    insight(f"Night refunds are higher: {h['q9_night']:.2f}% vs {h['q9_day']:.2f}%.")

# ══════════════════════════════════════════════════════════════
#  PAGE 4 — HOURLY OPERATIONS
# ══════════════════════════════════════════════════════════════
elif "Hourly" in page:
    hero("Midnight brings the biggest demand",
         "How orders, delivery time and contribution change from 12 AM to 3 AM.",
         "HOURLY OPERATIONS")
    qchip("Q3 · Q4 · Q5 · Q6")
    why("Shows demand falls after midnight but per-order contribution is stable. "
        "Answers the 'why not close at 3 AM' question.")

    hdf = D["hourly"].copy()
    # Defensive: support both old and new column names
    if "average_delivery_time" not in hdf.columns and "delivery_min" in hdf.columns:
        hdf["average_delivery_time"] = hdf["delivery_min"]
    if "average_contribution" not in hdf.columns and "var_cm" in hdf.columns:
        hdf["average_contribution"] = hdf["var_cm"]
    hdf["Hour"] = hdf["hour"].map({0: "12 AM", 1: "1 AM", 2: "2 AM", 3: "3 AM"})

    # KPIs — each guarded so a missing column never crashes the page
    busiest = (f"{int(hdf.loc[hdf['hour']==0,'total_orders'].iloc[0]):,} orders"
               if ("total_orders" in hdf.columns and (hdf["hour"]==0).any()) else "—")
    quietest = (f"{int(hdf.loc[hdf['hour']==3,'total_orders'].iloc[0]):,} orders"
                if ("total_orders" in hdf.columns and (hdf["hour"]==3).any()) else "—")
    avg_del  = (f"{hdf['average_delivery_time'].mean():.2f} min"
                if "average_delivery_time" in hdf.columns else "—")

    kpis([
        ("BUSIEST HOUR", "12 AM", busiest, GREEN),
        ("QUIETEST HOUR", "3 AM", quietest, AMBER),
        ("AVG NIGHT DELIVERY", avg_del, "Across four hours", BLUE),
        ("NIGHT ORDERS", f"{h['night_orders']:,}", "12 AM to 3:59 AM", PURPLE),
    ])

    # Bar: orders by hour
    if "total_orders" in hdf.columns:
        a, b = st.columns(2)
        with a:
            bars(hdf["Hour"], hdf["total_orders"], "Orders by night hour",
                 [PURPLE, BLUE, GREEN, AMBER], ",.0f",
                 hover_note="Delivered night orders")
            shows("Demand falls sharply after midnight.")
        with b:
            if "average_delivery_time" in hdf.columns:
                fig = go.Figure(go.Scatter(
                    x=hdf["Hour"], y=hdf["average_delivery_time"],
                    mode="lines+markers+text",
                    text=hdf["average_delivery_time"].map(lambda x: f"{x:.2f}"),
                    textposition="top center", textfont=dict(color=WHITE),
                    line=dict(color=BLUE, width=3),
                    marker=dict(size=10, color=PURPLE, line=dict(color=WHITE, width=1)),
                    hovertemplate="<b>%{x}</b><br>%{y:.2f} min<extra></extra>",
                ))
                fig.update_layout(title="Average delivery time by hour")
                layout(fig)
                shows("Delivery time is stable around 12.5 minutes across the night.")
            else:
                st.info("Delivery time not in hourly_night.csv — re-run analysis.py.")

    # Bar: contribution + on-time
    a, b = st.columns(2)
    with a:
        if "average_contribution" in hdf.columns:
            bars(hdf["Hour"], hdf["average_contribution"],
                 "Contribution per order (₹)",
                 [PURPLE, BLUE, GREEN, AMBER], ".2f", " ₹",
                 hover_note="Variable contribution before fixed cost")
            shows("Variable contribution per order is stable across night hours.")
    with b:
        ot_col = next((c for c in ["average_on_time", "on_time_rate"] if c in hdf.columns), None)
        if ot_col:
            bars(hdf["Hour"], hdf[ot_col], "On-time rate (%)",
                 [GREEN, GREEN, AMBER, AMBER], ".2f", "%",
                 hover_note="Against 15-min night promise")
            shows("On-time is stable around 80% across all four night hours.")

    # Table — only show columns that exist
    show_cols = [c for c in ["Hour", "total_orders", "average_delivery_time",
                             "average_contribution"] if c in hdf.columns]
    if show_cols:
        table(hdf[show_cols].round(2), "hourly_operations")

    insight("Closing at 3 AM would save nothing on the per-night ₹2,300 store cost "
            "unless cost actually falls with fewer hours. The data alone does not prove that.")

# ══════════════════════════════════════════════════════════════
#  PAGE 5 — STORE PROFITABILITY
# ══════════════════════════════════════════════════════════════
elif "Store Profitability" in page:
    hero("How much volume does a night store need?",
         "Actual order density vs break-even — and the gap by city.",
         "STORE PROFITABILITY")
    qchip("Q6 · Q7 + break-even")
    why("Translates the loss into orders per store per night — the operationally "
        "actionable number. Every city is below break-even.")
    kpis([
        ("NIGHT-ENABLED STORES", f"{h['stores']}", "Across four cities", BLUE),
        ("FIXED COST / STORE / NIGHT", "₹2,300", "From cost sheet", PURPLE),
        ("TOTAL FIXED NIGHT COST", f"₹{h['night_fixed_total']/100000:.2f} lakh",
         f"{h['stores']} stores × {h['nights']} nights", RED),
        ("BREAK-EVEN VOLUME", "≈ 49–51", "Orders/store/night", GREEN),
    ])

    c = city[city["City"].isin(selected_cities)] if selected_cities else city

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="Actual", x=c["City"], y=c["Actual orders/store/night"],
        marker_color=BLUE, text=c["Actual orders/store/night"].round(1),
        textposition="outside", textfont=dict(color=WHITE),
        hovertemplate="<b>%{x}</b><br>Actual: %{y:.1f}<extra></extra>",
    ))
    fig.add_trace(go.Bar(
        name="Break-even", x=c["City"], y=c["Break-even orders/store/night"],
        marker_color=GREEN, text=c["Break-even orders/store/night"].round(1),
        textposition="outside", textfont=dict(color=WHITE),
        hovertemplate="<b>%{x}</b><br>Break-even: %{y:.1f}<extra></extra>",
    ))
    fig.update_layout(title="Actual vs break-even orders per store per night",
                      barmode="group")
    layout(fig)
    shows("Every city is below break-even. Hyderabad and Gurugram need roughly "
          "double the current order density.")

    bars(c["City"], c["Extra orders needed"],
         "Additional orders needed per store per night",
         [CITY_COLORS[x] for x in c["City"]], ".1f", " orders",
         hover_note="Gap to break-even")
    shows("Bengaluru needs about 4.6 more orders/store/night; "
          "Hyderabad and Gurugram need about 26–28.")

    table(
        c[["City", "Actual orders/store/night",
           "Break-even orders/store/night", "Extra orders needed"]].round(2),
        "store_breakeven",
    )
    verdict("Break-even assumes variable contribution per order stays constant as "
            "volume rises and fixed cost does not increase. Extra demand may need "
            "more rider or store capacity.")

# ══════════════════════════════════════════════════════════════
#  PAGE 6 — CUSTOMER INTELLIGENCE
# ══════════════════════════════════════════════════════════════
elif "Customer Intelligence" in page:
    hero("Night customers show strong repeat behaviour",
         "How many customers return for another late-night order?",
         "CUSTOMER INTELLIGENCE")
    qchip("Q8")
    why("Answers whether night customers are repeat buyers. 85.72% repeat rate. "
        "Discount-repeat link is observational, not causal.")
    kpis([
        ("NIGHT-ACTIVE CUSTOMERS", f"{h['q8_active']:,}", "At least one night order", BLUE),
        ("REPEAT CUSTOMERS", f"{h['q8_repeat']:,}", "Two or more night orders", GREEN),
        ("NIGHT REPEAT RATE", f"{h['q8']:.2f}%", "Among night-active customers", PURPLE),
        ("ONE-TIME CUSTOMERS", f"{h['q8_active']-h['q8_repeat']:,}", "One night order only", AMBER),
    ])

    a, b = st.columns(2)
    with a:
        donut(["Repeat customers", "One-time customers"],
              [h["q8_repeat"], h["q8_active"] - h["q8_repeat"]],
              "Night customer repeat split", [GREEN, "#58627E"])
        shows(f"{h['q8']:.2f}% of night-active customers placed 2+ night orders.")
    with b:
        r = D["repeat"]
        bars(r["customer_type"], r["repeat_rate"],
             "Observed repeat rate by discount usage",
             [PURPLE, BLUE], ".2f", "%",
             hover_note="Observational, not causal")
        shows("Discount users show a higher observed repeat rate — but frequent "
              "customers have more chances to use a discount.")

    table(D["repeat"], "customer_segments")
    insight("The higher repeat rate among discount users does not prove discounts "
            "cause retention: frequent customers have more chances to use at least "
            "one discount.")

# ══════════════════════════════════════════════════════════════
#  PAGE 7 — DISCOUNTS & REFUNDS
# ══════════════════════════════════════════════════════════════
elif "Discounts" in page:
    hero("Promotions lift activity, but reduce contribution per order",
         "Discounts, refunds and the link to unit economics.",
         "DISCOUNTS & REFUNDS")
    qchip("Q9 + supporting")
    why("Shows the association between promotions and lower contribution, and the "
        "higher night refund rate. Observational — not proof of causation.")
    d = D["discount"]
    kpis([
        ("NIGHT REFUND RATE", f"{h['q9_night']:.2f}%", "Day: 1.81%", RED),
        ("DISCOUNTED NIGHT ORDERS",
         f"{int(d.loc[d['discount_group']=='Discounted','total_orders'].iloc[0]):,}",
         "Positive discount", PURPLE),
        ("NO-DISCOUNT ORDERS",
         f"{int(d.loc[d['discount_group']=='No Discount','total_orders'].iloc[0]):,}",
         "Night orders", BLUE),
        ("AVG DISCOUNT",
         f"₹{d.loc[d['discount_group']=='Discounted','average_discount'].iloc[0]:.2f}",
         "Per discounted order", AMBER),
    ])

    a, b = st.columns(2)
    with a:
        bars(d["discount_group"], d["average_contribution"],
             "Contribution per order (₹)", [RED, GREEN], ".2f", " ₹",
             hover_note="Before fixed store cost")
        shows("Discounted night orders contribute about ₹13 less per order.")
    with b:
        bars(d["discount_group"], d["average_order_value"],
             "Average order value (₹)", [PURPLE, BLUE], ".2f", " ₹",
             hover_note="Basket size")
        shows("Basket size is almost identical with or without a discount.")

    a, b = st.columns(2)
    with a:
        bars(["Night", "Day"], [h["q9_night"], h["q9_day"]],
             "Refund rate (%)", [RED, BLUE], ".2f", "%",
             hover_note="Share of GMV refunded")
        shows("Night refunds are 0.91 percentage points higher.")
    with b:
        bars(d["discount_group"], d["average_discount"],
             "Average discount per order (₹)", [PURPLE, BLUE], ".2f", " ₹",
             hover_note="Discount value")
        shows("The average discount is about ₹60 per discounted night order.")

    table(d, "discount_analysis")
    insight("This is an observed association, not proof the discount alone caused "
            "the lower contribution. The dataset does not explain the reasons for "
            "higher night refunds.")

# ══════════════════════════════════════════════════════════════
#  PAGE 8 — FREE-DELIVERY EXPERIMENT
# ══════════════════════════════════════════════════════════════
elif "Experiment" in page:
    hero("Free delivery is associated with more night orders",
         "Order frequency across all users assigned to each experiment group.",
         "EXPERIMENT ANALYSIS")
    qchip("Q12")
    why("Answers whether free delivery drives more night orders. +14.85% orders "
        "per user — order-frequency result, not profit.")
    e = D["exp"]
    ctrl = e.loc[e["experiment_group"] == "control"].iloc[0]
    free = e.loc[e["experiment_group"] == "free_delivery"].iloc[0]

    kpis([
        ("CONTROL USERS", f"{int(ctrl['assigned_users']):,}", "Assigned to control", BLUE),
        ("FREE-DELIVERY USERS", f"{int(free['assigned_users']):,}",
         "Assigned to free delivery", PURPLE),
        ("CONTROL ORDERS / USER", f"{ctrl['orders_per_user']:.4f}",
         "Night orders per assigned user", BLUE),
        ("FREE DELIVERY ORDERS / USER", f"{free['orders_per_user']:.4f}",
         f"+{h['q12_lift']:.2f}% observed lift", GREEN),
    ])
    verdict("OBSERVED ORDER-FREQUENCY LIFT",
            f"The free-delivery group placed {h['q12_lift']:.2f}% more night orders "
            "per assigned user. This is an order-frequency result, not yet a "
            "profitability result.")

    a, b = st.columns(2)
    with a:
        bars(e["experiment_group"], e["orders_per_user"],
             "Night orders per assigned user", [BLUE, GREEN], ".4f",
             hover_note="Night orders ÷ assigned users")
        shows(f"+{h['q12_lift']:.2f}% more night orders per user in free delivery.")
    with b:
        bars(e["experiment_group"], e["total_night_orders"],
             "Total night orders by group", [BLUE, PURPLE], ",.0f",
             hover_note="Total night orders")
        shows("Total night orders are higher in the free-delivery group.")

    table(e, "free_delivery_experiment")
    insight("Before scaling free delivery, account for waived delivery fees and "
            "compare contribution per assigned user. Statistical significance "
            "should also be checked.")

# ══════════════════════════════════════════════════════════════
#  PAGE 9 — CFO STRATEGY
# ══════════════════════════════════════════════════════════════
elif "CFO" in page:
    hero("Turn the analysis into a practical decision",
         "A targeted plan to improve night profitability without shutting every city.",
         "CFO STRATEGY")
    qchip("Decision + 8-week pilot")
    why("The decision: continue Bengaluru/Mumbai with break-even targets, pilot a "
        "smaller night footprint in Hyderabad/Gurugram, review after 8 weeks.")
    kpis([
        ("ESTIMATED NIGHT LOSS", f"₹{abs(h['night_loss'])/100000:.2f} lakh",
         f"Across {h['nights']} nights", RED),
        ("CLOSEST TO BREAK-EVEN", "Bengaluru",
         f"−₹{abs(h['q6_night']):.2f}/order at city level", GREEN),
        ("BIGGEST CITY LOSS", "Gurugram", "≈ ₹2.80 lakh", RED),
        ("PILOT REVIEW", "8 weeks", "Before permanent change", PURPLE),
    ])

    section("Recommended city-level direction")
    for name, status, color, desc in [
        ("BENGALURU", "CONTINUE & IMPROVE", GREEN,
         "Closest to break-even. Improve order density, basket size and rider efficiency."),
        ("MUMBAI", "IMPROVE WITH TARGETS", BLUE,
         "Continue with explicit order-volume and contribution targets."),
        ("HYDERABAD", "RESTRUCTURE", RED,
         "Pilot fewer night-enabled stores; track customer switching and lost demand."),
        ("GURUGRAM", "RESTRUCTURE", AMBER,
         "Pilot fewer night-enabled stores; track customer switching and lost demand."),
    ]:
        st.markdown(
            f'<div class="decision" style="border-left:4px solid {color}">'
            f'<div class="small-label">{name}</div>'
            f'<div style="font-family:Space Grotesk;font-size:15px;font-weight:700;'
            f'color:{color};margin:5px 0">{status}</div>'
            f'<div style="font-size:13px;color:{WHITE}">{desc}</div></div>',
            unsafe_allow_html=True,
        )

    section("8-week action plan")
    plan = pd.DataFrame({
        "Weeks": ["1–2", "1–2", "3–4", "3–6", "5–8", "8"],
        "Action": [
            "Set store-level contribution baselines; validate controllable fixed cost",
            "Review discount usage and refund reasons",
            "Pilot a smaller night footprint in selected Hyderabad and Gurugram stores",
            "Test basket-size and order-density improvements in Bengaluru and Mumbai",
            "Track customer migration, churn and service quality",
            "Make a city/store-level continue, change or pause decision",
        ],
        "Measure": [
            "Contribution/store-night; cost actually avoidable",
            "Refund rate; variable contribution/order",
            "Fixed cost saved; orders lost; customer churn",
            "Orders/store-night; AOV; contribution/order",
            "Repeat rate; day-order shift; complaints/refunds",
            "Contribution after fixed cost and customer impact",
        ],
    })
    table(plan, "cfo_action_plan")

    section("CFO memo (1 page)")
    st.markdown(f"""
**To:** CFO, Zippto  
**From:** Data Analyst (Gen AI)  
**Subject:** Night delivery — are late-night orders making or losing money?

**Finding.** Night delivery is loss-making after allocating fixed night-store cost:
about **₹{abs(h['night_loss'])/100000:.2f} lakh** over {h['nights']} nights, or
**−₹{abs(h['q6_night']):.2f} per night order**. The loss is concentrated:
Hyderabad and Gurugram cause about **78%** of it.

**Why.** Night baskets are smaller (₹{h['q4_night']:.2f} vs ₹{h['q4_day']:.2f}),
delivery is slower (12.51 vs 9.12 min), and refunds are higher
({h['q9_night']:.2f}% vs {h['q9_day']:.2f}%). Store order density is below
break-even in every city — Bengaluru by about 4.6 orders/store/night,
Hyderabad and Gurugram by about 26–28.

**Recommendation.**
- **Bengaluru and Mumbai:** continue with explicit break-even targets.
- **Hyderabad and Gurugram:** pilot a smaller night-store footprint and
  review after 8 weeks. Do not shut night service everywhere.

**Risks.** Break-even assumes fixed cost is actually avoidable when a store
pauses night service, and that customers do not shift to day orders or leave
Zippto. Both must be measured in the pilot.
    """)

    verdict("FINAL CFO RECOMMENDATION",
            "Continue night delivery in Bengaluru and Mumbai with explicit "
            "break-even targets. Restructure or pilot a smaller night-store "
            "footprint in Hyderabad and Gurugram. Review after eight weeks.")

    with st.expander("Limitations, assumptions and what not to claim"):
        st.markdown("""
- No item-level/menu data — product-category profitability cannot be assessed.
- No GPS, route-distance or traffic data — route or traffic causes cannot be established.
- Rider cost values are hourly cost assumptions, not petrol or fuel expenses.
- Free-delivery lift is an order-frequency result, not yet a profit result; statistical significance has not been tested.
- Discount vs repeat comparisons are observational, not causal.
- Break-even assumes variable contribution per order stays constant as volume rises and fixed cost is actually avoidable.
- Customer migration (night → day, or churn) is not fully modelled.
- City total CM values use rounded contribution/order and are approximate.
- On-time % is measured against different promise windows; night average delivery is slower despite a higher on-time %.
- The dashboard reads `outputs/` written by `analysis.py`. If those files are missing, it falls back to verified handbook values.
        """)

st.divider()
st.markdown(
    '<div class="footer">🌙 ZIP​PTO NIGHT OWL · Data Analyst (Gen AI) Challenge<br>'
    'Night = 12:00 AM–3:59 AM IST · Data source: outputs/ from analysis.py · '
    'Hover any chart for exact values</div>',
    unsafe_allow_html=True,
)