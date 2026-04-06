"""
SAM Finance Dashboard
Interactive personal finance tracker for Rob Stanford.
Deployed on Streamlit Cloud — accessible from any device.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import json
import re
import io
from collections import defaultdict
from datetime import datetime, timedelta

# ── PAGE CONFIG ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="SAM Finance",
    page_icon="$",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CONSTANTS ────────────────────────────────────────────────────────────────
RENT_MONTHLY = 1350.00
RENT_PAYMENT_1 = 675.00
RENT_PAYMENT_2 = 675.00
MONTHLY_INCOME = 5186.00

GREEN = "#00c853"
YELLOW = "#ffb300"
RED = "#ff1744"
MUTED = "#7986cb"
CARD_BG = "#1a1d27"
DARK_BG = "#0f1117"

KNOWN_SUBS = {
    "OPENAI": ("OpenAI ChatGPT", 20.00),
    "CHATGPT": ("OpenAI ChatGPT", 20.00),
    "CLAUDE": ("Claude/Anthropic", 20.00),
    "ANTHROPIC": ("Claude/Anthropic", 20.00),
    "PERPLEXITY": ("Perplexity AI", 19.99),
    "ROCKET MONEY": ("Rocket Money", 4.99),
    "ADOBE": ("Adobe", 24.99),
    "XBOX": ("Xbox Game Pass", 29.99),
    "PARAMOUNT": ("Paramount+", 15.85),
    "HULU": ("Hulu", 18.00),
    "PRIME VIDEO": ("Prime Video", 8.99),
    "APPLE.COM": ("Apple", 14.27),
    "APPLE COM": ("Apple", 14.27),
    "GOOGLE ONE": ("Google One", 2.99),
    "ACCUWEATHER": ("AccuWeather", 1.99),
    "PROPERTYREC": ("PropertyRec", 9.95),
    "RING.COM": ("Ring Security", 5.34),
    "RING SOLO": ("Ring Security", 5.34),
    "RING BASIC": ("Ring Security", 4.99),
    "RING PLAN": ("Ring Security", 5.34),
    "SPOTIFY": ("Spotify", 10.99),
    "NETFLIX": ("Netflix", 15.49),
    "DISNEY": ("Disney+", 7.99),
    "PEACOCK": ("Peacock", 7.99),
}


# ── CSS ──────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* Dark theme overrides */
    .stApp { background-color: #0f1117; }
    .metric-card {
        background: #1a1d27;
        border: 1px solid #2d3148;
        border-radius: 12px;
        padding: 20px;
        text-align: center;
    }
    .metric-label { color: #7986cb; font-size: 12px; letter-spacing: 2px; text-transform: uppercase; }
    .metric-green { color: #00c853; font-size: 28px; font-weight: 800; }
    .metric-red { color: #ff1744; font-size: 28px; font-weight: 800; }
    .metric-yellow { color: #ffb300; font-size: 28px; font-weight: 800; }
    .metric-muted { color: #7986cb; font-size: 28px; font-weight: 800; }
    .action-red {
        background: #2e0a0a; border-left: 4px solid #ff1744;
        padding: 12px 16px; margin: 8px 0; border-radius: 0 8px 8px 0;
        color: #ff1744; font-weight: 700;
    }
    .action-green {
        background: #0a2e1a; border-left: 4px solid #00c853;
        padding: 12px 16px; margin: 8px 0; border-radius: 0 8px 8px 0;
        color: #00c853; font-weight: 700;
    }
    .action-yellow {
        background: #2e2a0a; border-left: 4px solid #ffb300;
        padding: 12px 16px; margin: 8px 0; border-radius: 0 8px 8px 0;
        color: #ffb300; font-weight: 700;
    }
    .section-header {
        color: #7986cb; font-size: 11px; letter-spacing: 2px;
        text-transform: uppercase; margin-bottom: 12px;
    }
    div[data-testid="stSidebar"] { background-color: #1a1d27; }
    .status-good { color: #00c853; background: #00c85322; padding: 3px 10px; border-radius: 12px; font-weight: 700; }
    .status-watch { color: #ffb300; background: #ffb30022; padding: 3px 10px; border-radius: 12px; font-weight: 700; }
    .status-stop { color: #ff1744; background: #ff174422; padding: 3px 10px; border-radius: 12px; font-weight: 700; }
</style>
""", unsafe_allow_html=True)


# ── HELPERS ──────────────────────────────────────────────────────────────────
def parse_amount(s):
    s = str(s).strip()
    neg = "-" in s
    s = re.sub(r"[^0-9.]", "", s)
    try:
        return -float(s) if neg else float(s)
    except ValueError:
        return 0.0


def parse_date(s):
    s = str(s).strip().replace("PENDING - ", "")
    for fmt in ("%m/%d/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            pass
    return None


def classify(desc):
    d = desc.upper()
    if "IPO REALTY" in d:                          return ("Housing", "fixed")
    if "VZWRLSS" in d or "VERIZON" in d:           return ("Phone", "fixed")
    if "PROG SELECT" in d or "INS PREM" in d:      return ("Insurance", "fixed")
    if "PORTFOLIO RECOVERY" in d:                  return ("Debt Payment", "fixed")
    if "OVERDRAFT" in d:                           return ("Bank Fees", "stop")
    if "CAPITAL ONE" in d:                         return ("Credit Card Payment", "fixed")
    if "FPB" in d and "CARD" in d:                 return ("Credit Card Payment", "fixed")
    if "PAYCHEX" in d and "401" in d:              return ("401k", "good")
    if "ATLAS" in d or "ATLASFINANCIAL" in d:      return ("Loan Payment", "fixed")
    if "SEZZLE" in d:                              return ("Buy Now Pay Later", "stop")
    if "PUBLIX" in d:                              return ("Groceries", "watch")
    if "WALMART" in d or "WAL-MART" in d:          return ("Groceries", "watch")
    if "WINN-DIXIE" in d or "WINN DIXIE" in d:     return ("Groceries", "watch")
    if "COSTCO" in d or "SAMS CLUB" in d:          return ("Groceries", "watch")
    if "AMAZON.COM" in d or "AMZN MKTP" in d:      return ("Shopping: Amazon", "watch")
    if "AMAZON PRIME PMTS" in d:                   return ("Subscription", "stop")
    if "DUNKIN" in d:                              return ("Coffee/Dunkin", "stop")
    if "WAWA" in d:                                return ("Food & Coffee", "stop")
    if "7-ELEVEN" in d:                            return ("Food & Coffee", "stop")
    if "WENDYS" in d:                              return ("Fast Food", "stop")
    if "MCDONALD" in d:                            return ("Fast Food", "stop")
    if "CHICK-FIL" in d:                           return ("Fast Food", "stop")
    if "DAIRY QUEEN" in d:                         return ("Fast Food", "stop")
    if "SUBWAY" in d:                              return ("Fast Food", "stop")
    if "PIZZA" in d or "DOMINO" in d:              return ("Fast Food", "stop")
    if "LIQUOR" in d or "PAPPYS" in d or "PAPPY" in d: return ("Alcohol", "stop")
    if "RACETRAC" in d or "MIDWAY FOO" in d or "BP 0" in d or "BP5" in d or "MARATHON" in d: return ("Gas", "watch")
    if "UBER" in d:                                return ("Rideshare", "watch")
    if "PLAYST" in d or "PLAYSTATION" in d:        return ("Gaming", "stop")
    if "TRANSFER TO" in d or "ONLINE TRANSFER TO" in d: return ("Transfer to Savings", "good")
    if "ZELLE TO" in d or "ZEL TO" in d:           return ("Zelle Sent", "watch")
    if "SERVICE CHARGE" in d or "INTL PURCH" in d: return ("Bank Fees", "stop")
    if "PAYACTIV" in d:                            return ("Payactiv", "watch")
    for key in KNOWN_SUBS:
        if key in d:
            return ("Subscription", "stop")
    return ("Other", "watch")


def is_sub(desc):
    d = desc.upper()
    for key in KNOWN_SUBS:
        if key in d:
            return KNOWN_SUBS[key]
    return None


def load_csv(file_obj):
    """Load transactions from a PNC CSV file object."""
    txns = []
    content = file_obj.read().decode("utf-8")
    reader = csv.DictReader(io.StringIO(content))
    for row in reader:
        d = parse_date(row.get("Transaction Date", ""))
        amt = parse_amount(row.get("Amount", "0"))
        desc = row.get("Transaction Description", "").strip()
        if d and desc:
            cat, status = classify(desc)
            txns.append({
                "date": d,
                "amount": amt,
                "desc": desc,
                "category": cat,
                "status": status,
            })
    return txns


import csv

def load_csv_from_path(path):
    """Load transactions from a CSV file path."""
    txns = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            d = parse_date(row.get("Transaction Date", ""))
            amt = parse_amount(row.get("Amount", "0"))
            desc = row.get("Transaction Description", "").strip()
            if d and desc:
                cat, status = classify(desc)
                txns.append({
                    "date": d,
                    "amount": amt,
                    "desc": desc,
                    "category": cat,
                    "status": status,
                })
    return txns


def status_color(status):
    return {"good": GREEN, "watch": YELLOW, "stop": RED, "fixed": MUTED}.get(status, MUTED)


def status_label(status):
    return {"good": "GOOD", "watch": "WATCH", "stop": "STOP", "fixed": "FIXED"}.get(status, "")


# ── SIDEBAR ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### SAM Finance")
    st.markdown(f"<span style='color:{MUTED}'>Personal Finance Dashboard</span>", unsafe_allow_html=True)
    st.markdown("---")

    # Data source
    data_source = st.radio("Data Source", ["Upload CSV", "Load from Disk"], index=0)

    txns = []
    if data_source == "Upload CSV":
        uploaded = st.file_uploader("Drop your PNC CSV here", type=["csv"], accept_multiple_files=True)
        if uploaded:
            for f in uploaded:
                txns.extend(load_csv(f))
            st.success(f"Loaded {len(txns)} transactions from {len(uploaded)} file(s)")
    else:
        import os
        import glob
        search_dirs = [
            r"C:\Users\Sam\Desktop\Rocket Drive\Finance\Drops",
            r"C:\Users\Sam\Desktop\Rocket Drive\Finance\Archive",
        ]
        csv_files = []
        for d in search_dirs:
            if os.path.exists(d):
                csv_files.extend(glob.glob(os.path.join(d, "*.csv")))
        if csv_files:
            selected = st.multiselect("Select CSVs", csv_files, default=csv_files)
            for f in selected:
                txns.extend(load_csv_from_path(f))
            st.success(f"Loaded {len(txns)} transactions from {len(selected)} file(s)")
        else:
            st.warning("No CSVs found in Drops/ or Archive/")

    st.markdown("---")

    # Income settings
    st.markdown(f"<span class='section-header'>Settings</span>", unsafe_allow_html=True)
    monthly_income = st.number_input("Monthly Take-Home", value=MONTHLY_INCOME, step=100.0, format="%.2f")
    rent_monthly = st.number_input("Monthly Rent", value=RENT_MONTHLY, step=50.0, format="%.2f")


# ── MAIN CONTENT ─────────────────────────────────────────────────────────────
if not txns:
    st.markdown("""
    <div style="text-align:center; padding:100px 20px;">
        <div style="font-size:48px; margin-bottom:20px;">$</div>
        <h2 style="color:#7986cb;">SAM Finance Dashboard</h2>
        <p style="color:#e8eaf6; font-size:16px;">Upload a PNC CSV to get started.</p>
        <p style="color:#7986cb; font-size:14px;">
            PNC Online Banking &rarr; Account Activity &rarr; Download CSV
        </p>
    </div>
    """, unsafe_allow_html=True)
    st.stop()


# ── PROCESS DATA ─────────────────────────────────────────────────────────────
df = pd.DataFrame(txns)
df["date"] = pd.to_datetime(df["date"])
df = df.sort_values("date")

today = datetime.now()
week_ago = today - timedelta(days=7)
month_start = today.replace(day=1)

# Week data
week_df = df[df["date"] >= week_ago]
week_in = week_df[week_df["amount"] > 0]["amount"].sum()
week_out = week_df[week_df["amount"] < 0]["amount"].abs().sum()
week_net = week_in - week_out

# Month data
month_df = df[df["date"] >= month_start]
month_in = month_df[month_df["amount"] > 0]["amount"].sum()
month_out = month_df[month_df["amount"] < 0]["amount"].abs().sum()

# Rent
rent_paid = month_df[(month_df["amount"] < 0) & (month_df["desc"].str.upper().str.contains("IPO REALTY", na=False))]["amount"].abs().sum()
rent_remaining = max(0, rent_monthly - rent_paid)

# Payactiv
payactiv_week = week_df[(week_df["amount"] > 0) & (week_df["desc"].str.upper().str.contains("PAYACTIV", na=False))]["amount"].sum()

# Projections
days_elapsed = (today - month_start).days + 1
daily_burn = month_out / days_elapsed if days_elapsed > 0 else 0
if today.month == 12:
    next_month = today.replace(year=today.year + 1, month=1, day=1)
else:
    next_month = today.replace(month=today.month + 1, day=1)
days_left = (next_month - today).days
projected_spend = month_out + (daily_burn * days_left)
projected_net = monthly_income - projected_spend

# Rent due
day = today.day
if day <= 5:
    days_to_rent = (today.replace(day=5) - today).days
    next_rent_amount = RENT_PAYMENT_1
    rent_label = "1st payment"
elif day <= 15:
    days_to_rent = (today.replace(day=15) - today).days
    next_rent_amount = RENT_PAYMENT_2
    rent_label = "2nd payment"
else:
    days_to_rent = (next_month.replace(day=5) - today).days
    next_rent_amount = RENT_PAYMENT_1
    rent_label = "1st payment (next month)"


# ── HEADER ───────────────────────────────────────────────────────────────────
col_title, col_badge = st.columns([3, 1])
with col_title:
    st.markdown(f"<span class='section-header'>SAM Finance Report</span>", unsafe_allow_html=True)
    st.markdown(f"### {today.strftime('%A, %B %d, %Y')}")
with col_badge:
    if rent_remaining > 0 and days_to_rent <= 5:
        st.markdown('<div style="background:#2e0a0a;border:1px solid #ff1744;color:#ff1744;padding:8px 16px;border-radius:20px;font-size:13px;font-weight:800;letter-spacing:1px;text-align:center;margin-top:20px">ACTION NEEDED</div>', unsafe_allow_html=True)
    elif projected_net > 0:
        st.markdown('<div style="background:#0a2e1a;border:1px solid #00c853;color:#00c853;padding:8px 16px;border-radius:20px;font-size:13px;font-weight:800;letter-spacing:1px;text-align:center;margin-top:20px">ON TRACK</div>', unsafe_allow_html=True)


# ── ACTION ITEMS ─────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>What You Need To Do</span>", unsafe_allow_html=True)

if rent_remaining > 0 and days_to_rent <= 10:
    st.markdown(f'<div class="action-red">PAY RENT: ${rent_remaining:,.0f} due in {days_to_rent} days ({rent_label})</div>', unsafe_allow_html=True)
elif rent_remaining == 0:
    st.markdown(f'<div class="action-green">RENT PAID for {today.strftime("%B")} - nice work</div>', unsafe_allow_html=True)

if payactiv_week > 0:
    st.markdown(f'<div class="action-yellow">PAYACTIV: ${payactiv_week:,.0f} advanced this week - try to stop using this</div>', unsafe_allow_html=True)

if projected_net > 1000:
    st.markdown(f'<div class="action-green">PROJECTED +${projected_net:,.0f} this month - consider putting extra in Ally</div>', unsafe_allow_html=True)
elif projected_net < 0:
    st.markdown(f'<div class="action-red">PROJECTED -${abs(projected_net):,.0f} this month - cut spending NOW</div>', unsafe_allow_html=True)


# ── WEEK SCORECARD ───────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>This Week</span>", unsafe_allow_html=True)

c1, c2, c3 = st.columns(3)
with c1:
    st.markdown(f"""<div class="metric-card">
        <div class="metric-label">MONEY IN</div>
        <div class="metric-green">${week_in:,.2f}</div>
    </div>""", unsafe_allow_html=True)
with c2:
    st.markdown(f"""<div class="metric-card">
        <div class="metric-label">MONEY OUT</div>
        <div class="metric-red">${week_out:,.2f}</div>
    </div>""", unsafe_allow_html=True)
with c3:
    net_class = "metric-green" if week_net >= 0 else "metric-red"
    net_sign = "+" if week_net >= 0 else "-"
    st.markdown(f"""<div class="metric-card">
        <div class="metric-label">NET</div>
        <div class="{net_class}">{net_sign}${abs(week_net):,.2f}</div>
    </div>""", unsafe_allow_html=True)


# ── SPENDING BREAKDOWN ───────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>Where Your Money Went This Week</span>", unsafe_allow_html=True)

week_spending = week_df[week_df["amount"] < 0].copy()
if not week_spending.empty:
    week_spending["abs_amount"] = week_spending["amount"].abs()
    cat_totals = week_spending.groupby(["category", "status"])["abs_amount"].sum().reset_index()
    cat_totals = cat_totals.sort_values("abs_amount", ascending=False)

    col_chart, col_table = st.columns([1, 1])

    with col_chart:
        color_map = {}
        for _, row in cat_totals.iterrows():
            color_map[row["category"]] = status_color(row["status"])

        fig = px.bar(
            cat_totals, x="abs_amount", y="category",
            orientation="h",
            color="category",
            color_discrete_map=color_map,
        )
        fig.update_layout(
            plot_bgcolor=DARK_BG,
            paper_bgcolor=DARK_BG,
            font_color="#e8eaf6",
            showlegend=False,
            xaxis_title="Amount ($)",
            yaxis_title="",
            margin=dict(l=0, r=10, t=10, b=30),
            height=300,
        )
        fig.update_xaxes(gridcolor="#2d3148")
        fig.update_yaxes(gridcolor="#2d3148")
        st.plotly_chart(fig, use_container_width=True)

    with col_table:
        for _, row in cat_totals.iterrows():
            color = status_color(row["status"])
            label = status_label(row["status"])
            st.markdown(
                f'<div style="display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid #2d3148">'
                f'<span style="color:#e8eaf6">{row["category"]}</span>'
                f'<span><span style="color:{color};font-weight:700">${row["abs_amount"]:,.2f}</span> '
                f'<span style="background:{color}22;color:{color};padding:2px 8px;border-radius:10px;font-size:11px;font-weight:700;margin-left:8px">{label}</span></span>'
                f'</div>',
                unsafe_allow_html=True
            )


# ── RENT STATUS ──────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>Rent Status &mdash; {today.strftime('%B')}</span>", unsafe_allow_html=True)

rent_pct = min(100, int((rent_paid / rent_monthly) * 100)) if rent_monthly > 0 else 0
bar_color = GREEN if rent_pct == 100 else (YELLOW if rent_pct >= 50 else RED)

c1, c2 = st.columns([3, 1])
with c1:
    st.markdown(f"""
    <div style="margin-bottom:8px">
        <span style="color:#e8eaf6">Paid: <strong style="color:{bar_color}">${rent_paid:,.2f}</strong> of <strong>${rent_monthly:,.2f}</strong></span>
    </div>
    <div style="background:#2d3148;border-radius:6px;height:12px;width:100%">
        <div style="background:{bar_color};width:{rent_pct}%;height:12px;border-radius:6px"></div>
    </div>
    """, unsafe_allow_html=True)
with c2:
    st.markdown(f"""<div style="text-align:center;padding-top:5px">
        <div style="color:{bar_color};font-size:32px;font-weight:800">{rent_pct}%</div>
    </div>""", unsafe_allow_html=True)

if rent_remaining > 0:
    st.markdown(f'<div style="margin-top:8px;color:#7986cb;font-size:13px">Next: <strong style="color:#ffb300">${next_rent_amount:,.2f}</strong> ({rent_label}) due in <strong style="color:#ffb300">{days_to_rent} days</strong></div>', unsafe_allow_html=True)


# ── SUBSCRIPTIONS ────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>Subscriptions This Month</span>", unsafe_allow_html=True)

month_spending = month_df[month_df["amount"] < 0].copy()
subs_found = {}
for _, row in month_spending.iterrows():
    s = is_sub(row["desc"])
    if s:
        name, _ = s
        subs_found[name] = subs_found.get(name, 0) + abs(row["amount"])

if subs_found:
    sub_total = sum(subs_found.values())
    st.markdown(f"""<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
        <span style="color:#e8eaf6">Total: <strong style="color:{RED}">${sub_total:,.2f}/mo</strong></span>
        <span style="color:{RED};font-size:13px">That's <strong>${sub_total*12:,.0f}/year</strong></span>
    </div>""", unsafe_allow_html=True)

    for name, amt in sorted(subs_found.items(), key=lambda x: -x[1]):
        st.markdown(f'<div style="display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid #2d3148"><span style="color:#e8eaf6">{name}</span><span style="color:{RED};font-weight:600">${amt:,.2f}/mo</span></div>', unsafe_allow_html=True)
else:
    st.markdown(f'<div style="color:{GREEN}">No subscriptions detected this month</div>', unsafe_allow_html=True)


# ── MONTH PROJECTION ─────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>Month Projection</span>", unsafe_allow_html=True)

c1, c2, c3 = st.columns(3)
with c1:
    st.markdown(f"""<div class="metric-card">
        <div class="metric-label">SPENT SO FAR</div>
        <div class="metric-yellow">${month_out:,.2f}</div>
    </div>""", unsafe_allow_html=True)
with c2:
    st.markdown(f"""<div class="metric-card">
        <div class="metric-label">DAILY BURN</div>
        <div class="metric-yellow">${daily_burn:,.2f}/day</div>
    </div>""", unsafe_allow_html=True)
with c3:
    net_class = "metric-green" if projected_net >= 0 else "metric-red"
    net_sign = "+" if projected_net >= 0 else "-"
    st.markdown(f"""<div class="metric-card">
        <div class="metric-label">PROJECTED NET</div>
        <div class="{net_class}">{net_sign}${abs(projected_net):,.2f}</div>
    </div>""", unsafe_allow_html=True)

# Projection slider
st.markdown("<br>", unsafe_allow_html=True)
cut_amount = st.slider("What if you cut spending by this much per day?", 0, 50, 0, 5)
if cut_amount > 0:
    new_projected = monthly_income - (month_out + ((daily_burn - cut_amount) * days_left))
    improvement = new_projected - projected_net
    color = GREEN if new_projected >= 0 else RED
    sign = "+" if new_projected >= 0 else "-"
    st.markdown(f'<div style="color:{color};font-size:16px;font-weight:700">With ${cut_amount}/day cut: {sign}${abs(new_projected):,.2f}/month (+${improvement:,.0f} better)</div>', unsafe_allow_html=True)


# ── DAILY SPENDING TREND ─────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>Daily Spending Trend</span>", unsafe_allow_html=True)

daily = df[df["amount"] < 0].copy()
daily["abs_amount"] = daily["amount"].abs()
daily["day"] = daily["date"].dt.date
daily_totals = daily.groupby("day")["abs_amount"].sum().reset_index()
daily_totals.columns = ["Date", "Spent"]

if not daily_totals.empty:
    fig2 = go.Figure()
    fig2.add_trace(go.Bar(
        x=daily_totals["Date"],
        y=daily_totals["Spent"],
        marker_color=[RED if v > daily_burn * 1.5 else (YELLOW if v > daily_burn else GREEN) for v in daily_totals["Spent"]],
    ))
    fig2.add_hline(y=daily_burn, line_dash="dash", line_color=YELLOW, annotation_text=f"Avg: ${daily_burn:.0f}/day")
    fig2.update_layout(
        plot_bgcolor=DARK_BG,
        paper_bgcolor=DARK_BG,
        font_color="#e8eaf6",
        xaxis_title="",
        yaxis_title="Spent ($)",
        margin=dict(l=0, r=10, t=10, b=30),
        height=250,
    )
    fig2.update_xaxes(gridcolor="#2d3148")
    fig2.update_yaxes(gridcolor="#2d3148")
    st.plotly_chart(fig2, use_container_width=True)


# ── TRANSACTION TABLE ────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>All Transactions</span>", unsafe_allow_html=True)

# Filters
col_f1, col_f2, col_f3 = st.columns(3)
with col_f1:
    cat_filter = st.multiselect("Category", sorted(df["category"].unique()), default=None)
with col_f2:
    status_filter = st.multiselect("Status", ["good", "watch", "stop", "fixed"], default=None)
with col_f3:
    date_range = st.date_input("Date Range", value=(df["date"].min().date(), df["date"].max().date()))

filtered = df.copy()
if cat_filter:
    filtered = filtered[filtered["category"].isin(cat_filter)]
if status_filter:
    filtered = filtered[filtered["status"].isin(status_filter)]
if len(date_range) == 2:
    filtered = filtered[(filtered["date"].dt.date >= date_range[0]) & (filtered["date"].dt.date <= date_range[1])]

display_df = filtered[["date", "desc", "amount", "category", "status"]].copy()
display_df["date"] = display_df["date"].dt.strftime("%m/%d/%Y")
display_df["amount"] = display_df["amount"].apply(lambda x: f"${x:,.2f}" if x >= 0 else f"-${abs(x):,.2f}")
display_df.columns = ["Date", "Description", "Amount", "Category", "Status"]

st.dataframe(
    display_df,
    use_container_width=True,
    height=400,
    column_config={
        "Status": st.column_config.TextColumn(width="small"),
        "Amount": st.column_config.TextColumn(width="small"),
    }
)


# ── FOOTER ───────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f'<div style="text-align:center;color:{MUTED};font-size:12px">SAM Finance &mdash; automated personal finance dashboard<br>Drop your PNC CSV every Friday for updated reporting</div>', unsafe_allow_html=True)
