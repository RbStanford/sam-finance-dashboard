"""
SAM Finance Dashboard
Multi-account personal finance tracker for Rob Stanford.
Deployed on Streamlit Cloud at sam-finance.streamlit.app
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import json
import re
import csv
import io
import os
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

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
WEEKLY_NET_PAY = 1197.00  # after all deductions, no Payactiv
WEEKLY_SPENDING_CAP = 550.00
WEEKLY_ALLY_AUTO = 100.00
WEEKLY_CAPONE_AUTO = 46.16
ALLY_SAVINGS_TARGET = 2000.00
PLAN_START = datetime(2026, 4, 7)
PLAN_END = datetime(2026, 6, 1)

GREEN = "#00c853"
YELLOW = "#ffb300"
RED = "#ff1744"
MUTED = "#7986cb"
CARD_BG = "#1a1d27"
DARK_BG = "#0f1117"
BLUE = "#448aff"
PURPLE = "#b388ff"

KNOWN_SUBS = {
    "OPENAI": ("OpenAI ChatGPT", 20.00),
    "CHATGPT": ("OpenAI ChatGPT", 20.00),
    "CLAUDE": ("Claude/Anthropic", 20.00),
    "ANTHROPIC": ("Claude/Anthropic", 5.00),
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
    "NETFLIX": ("Netflix", 27.46),
    "DISNEY": ("Disney+", 7.99),
    "PEACOCK": ("Peacock", 7.99),
    "TWILIO": ("Twilio (SAM SMS)", 20.00),
    "HBO MAX": ("HBO Max", 18.49),
    "GOOGLE HBO": ("HBO Max", 18.49),
    "AMAZON PRIME PMTS": ("Amazon Prime", 3.39),
}


# ── CSS ──────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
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
    .metric-blue { color: #448aff; font-size: 28px; font-weight: 800; }
    .metric-purple { color: #b388ff; font-size: 28px; font-weight: 800; }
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
    .action-blue {
        background: #0a1a2e; border-left: 4px solid #448aff;
        padding: 12px 16px; margin: 8px 0; border-radius: 0 8px 8px 0;
        color: #448aff; font-weight: 700;
    }
    .section-header {
        color: #7986cb; font-size: 11px; letter-spacing: 2px;
        text-transform: uppercase; margin-bottom: 12px;
    }
    div[data-testid="stSidebar"] { background-color: #1a1d27; }
    .status-good { color: #00c853; }
    .status-watch { color: #ffb300; }
    .status-stop { color: #ff1744; }
    .progress-bar-outer {
        background: #2d3148; border-radius: 6px; height: 14px; width: 100%;
    }
    .progress-bar-inner {
        height: 14px; border-radius: 6px; transition: width 0.3s;
    }
    .account-card {
        background: #1a1d27; border: 1px solid #2d3148; border-radius: 12px;
        padding: 16px; margin-bottom: 8px;
    }
    .account-name { color: #7986cb; font-size: 11px; letter-spacing: 1px; text-transform: uppercase; }
    .account-balance { font-size: 24px; font-weight: 800; }
    .rule-card {
        background: #1a1d27; border: 1px solid #2d3148; border-radius: 10px;
        padding: 14px 18px; margin: 6px 0; display: flex; align-items: center; gap: 12px;
    }
    .rule-num {
        background: #448aff22; color: #448aff; font-weight: 800; font-size: 16px;
        width: 32px; height: 32px; border-radius: 50%; display: flex;
        align-items: center; justify-content: center; flex-shrink: 0;
    }
    .rule-text { color: #e8eaf6; font-size: 14px; }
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
    if "CIRCLE C" in d:                            return ("Alcohol", "stop")
    if "OLD TOWN WINE" in d:                       return ("Alcohol", "stop")
    if "RACETRAC" in d or "MIDWAY FOO" in d or "BP 0" in d or "BP5" in d or "MARATHON" in d or "SHELL OIL" in d: return ("Gas", "watch")
    if "UBER" in d:                                return ("Rideshare", "watch")
    if "PLAYST" in d or "PLAYSTATION" in d:        return ("Gaming", "stop")
    if "TRANSFER TO" in d or "ONLINE TRANSFER TO" in d: return ("Transfer to Savings", "good")
    if "ZELLE TO" in d or "ZEL TO" in d:           return ("Zelle Sent", "watch")
    if "ZELLE FROM" in d or "ZEL FROM" in d:       return ("Zelle Received", "good")
    if "SERVICE CHARGE" in d or "INTL PURCH" in d: return ("Bank Fees", "stop")
    if "PAYACTIV" in d:                            return ("Payactiv", "stop")
    if "BEALLS" in d:                              return ("Shopping", "watch")
    if "HOME DEPOT" in d:                          return ("Home Improvement", "watch")
    if "HARBOR FREIGHT" in d:                      return ("Home Improvement", "watch")
    if "WALGREENS" in d or "CVS" in d:             return ("Pharmacy", "watch")
    if "CASA AMIGOS" in d:                         return ("Dining", "stop")
    if "MIDWAYUSA" in d:                           return ("Shopping", "watch")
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


def status_color(status):
    return {"good": GREEN, "watch": YELLOW, "stop": RED, "fixed": MUTED}.get(status, MUTED)


def status_label(status):
    return {"good": "GOOD", "watch": "WATCH", "stop": "STOP", "fixed": "FIXED"}.get(status, "")


def make_progress_bar(pct, color):
    pct = min(100, max(0, int(pct)))
    return f'''<div class="progress-bar-outer">
        <div class="progress-bar-inner" style="background:{color};width:{pct}%"></div>
    </div>'''


# ── DATA LOADING ─────────────────────────────────────────────────────────────
DATA_DIR = Path(__file__).parent / "data"


@st.cache_data
def load_pnc():
    """Load PNC transactions from bundled CSV."""
    txns = []
    path = DATA_DIR / "pnc_x5157.csv"
    if not path.exists():
        return txns
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            d = parse_date(row.get("Transaction Date", ""))
            amt = parse_amount(row.get("Amount", "0"))
            desc = row.get("Transaction Description", "").strip()
            if d and desc:
                cat, status = classify(desc)
                txns.append({
                    "date": d, "amount": amt, "desc": desc,
                    "category": cat, "status": status, "account": "PNC x5157",
                })
    return txns


@st.cache_data
def load_ally():
    """Load Ally savings transactions from bundled CSV."""
    txns = []
    path = DATA_DIR / "ally_savings.csv"
    if not path.exists():
        return txns
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            d = parse_date(row.get("Date", "").strip())
            amt_str = row.get(" Amount", row.get("Amount", "0")).strip()
            amt = float(amt_str) if amt_str else 0.0
            desc = row.get(" Description", row.get("Description", "")).strip()
            txn_type = row.get(" Type", row.get("Type", "")).strip()
            if d and desc:
                if "PAYROLL" in desc.upper():
                    cat, status = "Payroll Deposit", "good"
                elif "Interest" in desc:
                    cat, status = "Interest", "good"
                elif amt < 0:
                    cat, status = "Withdrawal to CapOne", "stop"
                else:
                    cat, status = "Other", "watch"
                txns.append({
                    "date": d, "amount": amt, "desc": desc,
                    "category": cat, "status": status, "account": "Ally Savings",
                })
    return txns


@st.cache_data
def load_capone_cc():
    """Load Capital One CC transactions from bundled JSON."""
    path = DATA_DIR / "capone_cc_8521.json"
    if not path.exists():
        return [], {}
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    txns = []
    for t in data.get("transactions", []):
        d = parse_date(t["date"])
        if d:
            cat, status = classify(t["description"])
            txns.append({
                "date": d, "amount": t["amount"], "desc": t["description"],
                "category": cat, "status": status, "account": "CapOne CC x8521",
            })
    meta = {
        "balance": data["statements"][-1]["new_balance"] if data.get("statements") else 0,
        "limit": data.get("credit_limit", 300),
        "apr": data.get("apr", 28.99),
        "due_date": data["statements"][-1]["due_date"] if data.get("statements") else "",
        "available": data["statements"][-1]["available_credit"] if data.get("statements") else 0,
    }
    return txns, meta


@st.cache_data
def load_capone_checking():
    """Load Capital One Checking transactions from bundled JSON."""
    path = DATA_DIR / "capone_checking_7669.json"
    if not path.exists():
        return [], {}
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    txns = []
    for t in data.get("transactions", []):
        d = parse_date(t["date"])
        amt = t["amount"]
        if d and amt != 0:
            cat, status = classify(t["description"])
            txns.append({
                "date": d, "amount": amt, "desc": t["description"],
                "category": cat, "status": status, "account": "CapOne Chk x7669",
            })
    meta = {
        "balance": data.get("closing_balance", 0),
        "period": data.get("period", ""),
    }
    return txns, meta


# Load all data
pnc_txns = load_pnc()
ally_txns = load_ally()
capone_cc_txns, cc_meta = load_capone_cc()
capone_chk_txns, chk_meta = load_capone_checking()

all_txns = pnc_txns + ally_txns + capone_cc_txns + capone_chk_txns


# ── SIDEBAR ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### SAM Finance")
    st.markdown(f"<span style='color:{MUTED}'>Multi-Account Dashboard</span>", unsafe_allow_html=True)
    st.markdown("---")

    # Data summary
    st.markdown(f"<span class='section-header'>Data Loaded</span>", unsafe_allow_html=True)
    st.markdown(f"PNC x5157: **{len(pnc_txns):,}** transactions")
    st.markdown(f"Ally Savings: **{len(ally_txns)}** transactions")
    st.markdown(f"CapOne CC x8521: **{len(capone_cc_txns)}** transactions")
    st.markdown(f"CapOne Chk x7669: **{len(capone_chk_txns)}** transactions")
    st.markdown(f"**Total: {len(all_txns):,}**")

    st.markdown("---")

    # Optional CSV upload to refresh PNC data
    st.markdown(f"<span class='section-header'>Update PNC Data</span>", unsafe_allow_html=True)
    uploaded = st.file_uploader("Drop new PNC CSV here", type=["csv"])
    if uploaded:
        new_txns = []
        content = uploaded.read().decode("utf-8")
        for row in csv.DictReader(io.StringIO(content)):
            d = parse_date(row.get("Transaction Date", ""))
            amt = parse_amount(row.get("Amount", "0"))
            desc = row.get("Transaction Description", "").strip()
            if d and desc:
                cat, status = classify(desc)
                new_txns.append({
                    "date": d, "amount": amt, "desc": desc,
                    "category": cat, "status": status, "account": "PNC x5157",
                })
        if new_txns:
            # Replace PNC data with uploaded
            all_txns = [t for t in all_txns if t["account"] != "PNC x5157"] + new_txns
            pnc_txns = new_txns
            st.success(f"Loaded {len(new_txns)} fresh PNC transactions")

    st.markdown("---")
    st.markdown(f"<span style='color:{MUTED};font-size:11px'>Last data: April 5, 2026</span>", unsafe_allow_html=True)


# ── PROCESS DATA ─────────────────────────────────────────────────────────────
if not all_txns:
    st.markdown("""
    <div style="text-align:center; padding:100px 20px;">
        <div style="font-size:48px; margin-bottom:20px;">$</div>
        <h2 style="color:#7986cb;">SAM Finance Dashboard</h2>
        <p style="color:#e8eaf6;">No data files found in data/ folder.</p>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

df = pd.DataFrame(all_txns)
df["date"] = pd.to_datetime(df["date"])
df = df.sort_values("date")

pnc_df = df[df["account"] == "PNC x5157"]
ally_df = df[df["account"] == "Ally Savings"]
cc_df = df[df["account"] == "CapOne CC x8521"]
chk_df = df[df["account"] == "CapOne Chk x7669"]

today = datetime.now()
week_start = today - timedelta(days=today.weekday())  # Monday of this week
week_ago = today - timedelta(days=7)
month_start = today.replace(day=1)


# ── 60-DAY PLAN TRACKER ─────────────────────────────────────────────────────
st.markdown(f"<span class='section-header'>60-Day Plan -- April 7 to June 1, 2026</span>", unsafe_allow_html=True)

plan_days_total = (PLAN_END - PLAN_START).days
plan_days_elapsed = max(0, (today - PLAN_START).days)
plan_week = min(8, max(1, (plan_days_elapsed // 7) + 1))
plan_pct = min(100, int((plan_days_elapsed / plan_days_total) * 100))

# Ally savings: calculate actual balance from transactions
ally_deposits = sum(t["amount"] for t in ally_txns if t["amount"] > 0)
ally_withdrawals = sum(t["amount"] for t in ally_txns if t["amount"] < 0)
ally_balance = ally_deposits + ally_withdrawals  # withdrawals are negative
ally_pct = min(100, int((max(0, ally_balance) / ALLY_SAVINGS_TARGET) * 100))

# Payactiv usage detection (in PNC since plan start)
plan_pnc = pnc_df[pnc_df["date"] >= pd.Timestamp(PLAN_START)]
payactiv_since_plan = plan_pnc[plan_pnc["desc"].str.upper().str.contains("PAYACTIV", na=False)]
payactiv_free = len(payactiv_since_plan) == 0

# Weekly spending (PNC only, current week, outflows only, exclude fixed)
this_week_pnc = pnc_df[(pnc_df["date"] >= pd.Timestamp(week_ago)) & (pnc_df["amount"] < 0)]
# Exclude rent, insurance, debt payments from weekly cap
discretionary = this_week_pnc[~this_week_pnc["status"].isin(["fixed"])]
week_spend = discretionary["amount"].abs().sum()
week_spend_pct = min(100, int((week_spend / WEEKLY_SPENDING_CAP) * 100))

# Plan header cards
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f"""<div class="metric-card">
        <div class="metric-label">WEEK</div>
        <div class="metric-blue">{plan_week} of 8</div>
    </div>""", unsafe_allow_html=True)
with c2:
    ally_color = GREEN if ally_balance >= 500 else (YELLOW if ally_balance > 0 else RED)
    st.markdown(f"""<div class="metric-card">
        <div class="metric-label">ALLY SAVINGS</div>
        <div style="color:{ally_color};font-size:28px;font-weight:800">${max(0, ally_balance):,.2f}</div>
        <div style="color:{MUTED};font-size:11px">of $2,000 goal</div>
    </div>""", unsafe_allow_html=True)
with c3:
    cap_color = GREEN if week_spend <= WEEKLY_SPENDING_CAP * 0.8 else (YELLOW if week_spend <= WEEKLY_SPENDING_CAP else RED)
    st.markdown(f"""<div class="metric-card">
        <div class="metric-label">WEEKLY SPEND</div>
        <div style="color:{cap_color};font-size:28px;font-weight:800">${week_spend:,.0f}</div>
        <div style="color:{MUTED};font-size:11px">of $550 cap</div>
    </div>""", unsafe_allow_html=True)
with c4:
    pa_color = GREEN if payactiv_free else RED
    pa_text = "CLEAN" if payactiv_free else "USED"
    st.markdown(f"""<div class="metric-card">
        <div class="metric-label">PAYACTIV</div>
        <div style="color:{pa_color};font-size:28px;font-weight:800">{pa_text}</div>
        <div style="color:{MUTED};font-size:11px">since Apr 7</div>
    </div>""", unsafe_allow_html=True)

# Progress bars
col_p1, col_p2 = st.columns(2)
with col_p1:
    st.markdown(f"<span style='color:{MUTED};font-size:11px'>PLAN PROGRESS ({plan_pct}%)</span>", unsafe_allow_html=True)
    st.markdown(make_progress_bar(plan_pct, BLUE), unsafe_allow_html=True)
with col_p2:
    st.markdown(f"<span style='color:{MUTED};font-size:11px'>SAVINGS GOAL ({ally_pct}%)</span>", unsafe_allow_html=True)
    ally_bar_color = GREEN if ally_pct >= 25 else (YELLOW if ally_pct > 0 else RED)
    st.markdown(make_progress_bar(ally_pct, ally_bar_color), unsafe_allow_html=True)

# Three rules reminder
st.markdown("<br>", unsafe_allow_html=True)
st.markdown(f"""
<div class="rule-card"><div class="rule-num">1</div><div class="rule-text">$550/wk spending cap. No exceptions.</div></div>
<div class="rule-card"><div class="rule-num">2</div><div class="rule-text">Ally is a black hole -- money in, nothing out.</div></div>
<div class="rule-card"><div class="rule-num">3</div><div class="rule-text">No Payactiv. If short, stretch what you have.</div></div>
""", unsafe_allow_html=True)


# ── ACTION ITEMS ─────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>What You Need To Do</span>", unsafe_allow_html=True)

# Rent
month_pnc = pnc_df[pnc_df["date"] >= pd.Timestamp(month_start)]
rent_paid = month_pnc[(month_pnc["amount"] < 0) & (month_pnc["desc"].str.upper().str.contains("IPO REALTY", na=False))]["amount"].abs().sum()
rent_remaining = max(0, RENT_MONTHLY - rent_paid)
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
    if today.month == 12:
        next_month = today.replace(year=today.year + 1, month=1, day=5)
    else:
        next_month = today.replace(month=today.month + 1, day=5)
    days_to_rent = (next_month - today).days
    next_rent_amount = RENT_PAYMENT_1
    rent_label = "1st payment (next month)"

if rent_remaining > 0 and days_to_rent <= 10:
    st.markdown(f'<div class="action-red">PAY RENT: ${rent_remaining:,.0f} due in {days_to_rent} days ({rent_label})</div>', unsafe_allow_html=True)
elif rent_remaining == 0:
    st.markdown(f'<div class="action-green">RENT PAID for {today.strftime("%B")}</div>', unsafe_allow_html=True)

# Payactiv warning
if not payactiv_free:
    pa_total = payactiv_since_plan[payactiv_since_plan["amount"] > 0]["amount"].sum()
    st.markdown(f'<div class="action-red">PAYACTIV USED since plan start -- ${pa_total:,.0f} advanced. STOP.</div>', unsafe_allow_html=True)
else:
    if plan_days_elapsed >= 7:
        st.markdown(f'<div class="action-green">PAYACTIV FREE for {plan_days_elapsed} days</div>', unsafe_allow_html=True)

# Weekly spending
if week_spend > WEEKLY_SPENDING_CAP:
    over = week_spend - WEEKLY_SPENDING_CAP
    st.markdown(f'<div class="action-red">OVER BUDGET: ${over:,.0f} over $550 weekly cap</div>', unsafe_allow_html=True)
elif week_spend > WEEKLY_SPENDING_CAP * 0.8:
    remaining = WEEKLY_SPENDING_CAP - week_spend
    st.markdown(f'<div class="action-yellow">BUDGET WARNING: ${remaining:,.0f} left this week</div>', unsafe_allow_html=True)
else:
    remaining = WEEKLY_SPENDING_CAP - week_spend
    st.markdown(f'<div class="action-green">ON BUDGET: ${remaining:,.0f} left this week</div>', unsafe_allow_html=True)

# CapOne CC due date
if cc_meta.get("due_date"):
    due = datetime.strptime(cc_meta["due_date"], "%Y-%m-%d")
    days_to_due = (due - today).days
    if days_to_due <= 14 and cc_meta["balance"] > 0:
        st.markdown(f'<div class="action-yellow">CAPONE CC: ${cc_meta["balance"]:,.2f} due {cc_meta["due_date"]} ({days_to_due} days) -- KILL THIS CARD</div>', unsafe_allow_html=True)

# Ally leak
ally_recent_withdrawals = [t for t in ally_txns if t["amount"] < 0 and parse_date(str(t["date"].strftime("%Y-%m-%d") if isinstance(t["date"], datetime) else t["date"])) and t["date"] >= PLAN_START]
if ally_recent_withdrawals:
    leak_total = sum(abs(t["amount"]) for t in ally_recent_withdrawals)
    st.markdown(f'<div class="action-red">ALLY LEAK: ${leak_total:,.0f} withdrawn since plan start. BLACK HOLE RULE BROKEN.</div>', unsafe_allow_html=True)


# ── ALL ACCOUNTS OVERVIEW ────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>All Accounts</span>", unsafe_allow_html=True)

# Calculate PNC balance (most recent known balance from running total)
# Use sum of all transactions as proxy since we don't have statement balance
pnc_recent = pnc_df[pnc_df["date"] >= pd.Timestamp(today - timedelta(days=30))]
pnc_month_in = pnc_recent[pnc_recent["amount"] > 0]["amount"].sum()
pnc_month_out = pnc_recent[pnc_recent["amount"] < 0]["amount"].abs().sum()

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f"""<div class="account-card">
        <div class="account-name">PNC Checking x5157</div>
        <div style="color:{MUTED};font-size:13px">30-day flow</div>
        <div style="color:{GREEN};font-size:16px;font-weight:700">+${pnc_month_in:,.0f} in</div>
        <div style="color:{RED};font-size:16px;font-weight:700">-${pnc_month_out:,.0f} out</div>
    </div>""", unsafe_allow_html=True)
with c2:
    ally_color = GREEN if ally_balance > 0 else RED
    st.markdown(f"""<div class="account-card">
        <div class="account-name">Ally Savings</div>
        <div class="account-balance" style="color:{ally_color}">${max(0, ally_balance):,.2f}</div>
        <div style="color:{MUTED};font-size:13px">Target: $2,000</div>
    </div>""", unsafe_allow_html=True)
with c3:
    st.markdown(f"""<div class="account-card">
        <div class="account-name">CapOne Chk x7669</div>
        <div class="account-balance" style="color:{MUTED}">${chk_meta.get('balance', 0):,.2f}</div>
        <div style="color:{MUTED};font-size:13px">Subs drain account</div>
    </div>""", unsafe_allow_html=True)
with c4:
    cc_bal = cc_meta.get("balance", 0)
    cc_color = RED if cc_bal > 0 else GREEN
    st.markdown(f"""<div class="account-card">
        <div class="account-name">CapOne CC x8521</div>
        <div class="account-balance" style="color:{cc_color}">-${cc_bal:,.2f}</div>
        <div style="color:{MUTED};font-size:13px">${cc_meta.get('available', 0):,.0f} available / $300 limit</div>
    </div>""", unsafe_allow_html=True)


# ── ALLY SAVINGS HEALTH ──────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>Ally Savings Health</span>", unsafe_allow_html=True)

col_ally1, col_ally2 = st.columns([2, 1])
with col_ally1:
    # Build cumulative balance over time
    ally_sorted = ally_df.sort_values("date")
    if not ally_sorted.empty:
        ally_sorted = ally_sorted.copy()
        ally_sorted["cumulative"] = ally_sorted["amount"].cumsum()

        fig_ally = go.Figure()
        fig_ally.add_trace(go.Scatter(
            x=ally_sorted["date"], y=ally_sorted["cumulative"],
            mode="lines+markers",
            line=dict(color=GREEN, width=2),
            marker=dict(
                color=[GREEN if a >= 0 else RED for a in ally_sorted["amount"]],
                size=8,
            ),
            fill="tozeroy",
            fillcolor="rgba(0,200,83,0.1)",
        ))
        fig_ally.add_hline(y=2000, line_dash="dash", line_color=BLUE,
                          annotation_text="$2,000 goal", annotation_position="top left")
        fig_ally.update_layout(
            plot_bgcolor=DARK_BG, paper_bgcolor=DARK_BG, font_color="#e8eaf6",
            xaxis_title="", yaxis_title="Balance ($)",
            margin=dict(l=0, r=10, t=10, b=30), height=250,
            showlegend=False,
        )
        fig_ally.update_xaxes(gridcolor="#2d3148")
        fig_ally.update_yaxes(gridcolor="#2d3148")
        st.plotly_chart(fig_ally, use_container_width=True)

with col_ally2:
    st.markdown(f"""<div class="metric-card" style="margin-bottom:8px">
        <div class="metric-label">TOTAL IN</div>
        <div class="metric-green">${ally_deposits:,.2f}</div>
    </div>""", unsafe_allow_html=True)
    st.markdown(f"""<div class="metric-card" style="margin-bottom:8px">
        <div class="metric-label">TOTAL OUT</div>
        <div class="metric-red">${abs(ally_withdrawals):,.2f}</div>
    </div>""", unsafe_allow_html=True)
    leak_pct = int((abs(ally_withdrawals) / ally_deposits * 100)) if ally_deposits > 0 else 0
    leak_color = RED if leak_pct > 50 else (YELLOW if leak_pct > 20 else GREEN)
    st.markdown(f"""<div class="metric-card">
        <div class="metric-label">LEAK RATE</div>
        <div style="color:{leak_color};font-size:28px;font-weight:800">{leak_pct}%</div>
    </div>""", unsafe_allow_html=True)


# ── WEEKLY SPENDING vs CAP ───────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>Weekly Spending vs $550 Cap</span>", unsafe_allow_html=True)

# Get last 8 weeks of PNC discretionary spending
week_data = []
for w in range(8):
    wk_end = today - timedelta(days=7 * w)
    wk_start = wk_end - timedelta(days=7)
    wk_pnc = pnc_df[(pnc_df["date"] >= pd.Timestamp(wk_start)) & (pnc_df["date"] < pd.Timestamp(wk_end)) & (pnc_df["amount"] < 0)]
    wk_disc = wk_pnc[~wk_pnc["status"].isin(["fixed"])]
    total = wk_disc["amount"].abs().sum()
    week_data.append({"week": wk_start.strftime("%m/%d"), "spent": total})

week_data.reverse()
if week_data:
    wk_df = pd.DataFrame(week_data)
    fig_wk = go.Figure()
    fig_wk.add_trace(go.Bar(
        x=wk_df["week"], y=wk_df["spent"],
        marker_color=[RED if v > WEEKLY_SPENDING_CAP else (YELLOW if v > WEEKLY_SPENDING_CAP * 0.8 else GREEN) for v in wk_df["spent"]],
    ))
    fig_wk.add_hline(y=WEEKLY_SPENDING_CAP, line_dash="dash", line_color=RED,
                     annotation_text="$550 cap", annotation_position="top left")
    fig_wk.update_layout(
        plot_bgcolor=DARK_BG, paper_bgcolor=DARK_BG, font_color="#e8eaf6",
        xaxis_title="Week starting", yaxis_title="Discretionary Spend ($)",
        margin=dict(l=0, r=10, t=10, b=30), height=250,
        showlegend=False,
    )
    fig_wk.update_xaxes(gridcolor="#2d3148")
    fig_wk.update_yaxes(gridcolor="#2d3148")
    st.plotly_chart(fig_wk, use_container_width=True)


# ── SPENDING BREAKDOWN (This Week) ──────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>Where Your Money Went This Week</span>", unsafe_allow_html=True)

week_spending = pnc_df[(pnc_df["date"] >= pd.Timestamp(week_ago)) & (pnc_df["amount"] < 0)].copy()
if not week_spending.empty:
    week_spending["abs_amount"] = week_spending["amount"].abs()
    cat_totals = week_spending.groupby(["category", "status"])["abs_amount"].sum().reset_index()
    cat_totals = cat_totals.sort_values("abs_amount", ascending=False)

    col_chart, col_table = st.columns([1, 1])

    with col_chart:
        color_map = {row["category"]: status_color(row["status"]) for _, row in cat_totals.iterrows()}
        fig = px.bar(
            cat_totals, x="abs_amount", y="category", orientation="h",
            color="category", color_discrete_map=color_map,
        )
        fig.update_layout(
            plot_bgcolor=DARK_BG, paper_bgcolor=DARK_BG, font_color="#e8eaf6",
            showlegend=False, xaxis_title="Amount ($)", yaxis_title="",
            margin=dict(l=0, r=10, t=10, b=30), height=300,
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
else:
    st.markdown(f'<div style="color:{MUTED}">No PNC transactions this week.</div>', unsafe_allow_html=True)


# ── SUBSCRIPTIONS (ALL ACCOUNTS) ────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>All Subscriptions (PNC + CapOne Checking)</span>", unsafe_allow_html=True)

# Combine PNC and CapOne checking for sub detection
combined_for_subs = pd.concat([pnc_df, chk_df])
recent_60d = combined_for_subs[combined_for_subs["date"] >= pd.Timestamp(today - timedelta(days=60))]
subs_spending = recent_60d[recent_60d["amount"] < 0]

subs_found = {}
for _, row in subs_spending.iterrows():
    s = is_sub(row["desc"])
    if s:
        name, _ = s
        if name not in subs_found:
            subs_found[name] = {"total": 0, "account": row["account"], "count": 0}
        subs_found[name]["total"] += abs(row["amount"])
        subs_found[name]["count"] += 1

if subs_found:
    # Estimate monthly by averaging
    sub_monthly = {}
    for name, info in subs_found.items():
        monthly_est = info["total"] / 2  # 60 days = ~2 months
        sub_monthly[name] = {"monthly": monthly_est, "account": info["account"]}

    sub_total_mo = sum(v["monthly"] for v in sub_monthly.values())

    st.markdown(f"""<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
        <span style="color:#e8eaf6">Estimated Monthly: <strong style="color:{RED}">${sub_total_mo:,.2f}/mo</strong></span>
        <span style="color:{RED};font-size:13px">That's <strong>${sub_total_mo*12:,.0f}/year</strong></span>
    </div>""", unsafe_allow_html=True)

    for name, info in sorted(sub_monthly.items(), key=lambda x: -x[1]["monthly"]):
        acct_badge = f'<span style="background:#2d3148;color:{MUTED};padding:2px 6px;border-radius:6px;font-size:10px;margin-left:8px">{info["account"]}</span>'
        st.markdown(
            f'<div style="display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid #2d3148">'
            f'<span style="color:#e8eaf6">{name}{acct_badge}</span>'
            f'<span style="color:{RED};font-weight:600">~${info["monthly"]:,.2f}/mo</span></div>',
            unsafe_allow_html=True
        )
else:
    st.markdown(f'<div style="color:{GREEN}">No subscriptions detected</div>', unsafe_allow_html=True)


# ── RENT STATUS ──────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>Rent Status -- {today.strftime('%B')}</span>", unsafe_allow_html=True)

rent_pct = min(100, int((rent_paid / RENT_MONTHLY) * 100)) if RENT_MONTHLY > 0 else 0
bar_color = GREEN if rent_pct == 100 else (YELLOW if rent_pct >= 50 else RED)

c1, c2 = st.columns([3, 1])
with c1:
    st.markdown(f"""
    <div style="margin-bottom:8px">
        <span style="color:#e8eaf6">Paid: <strong style="color:{bar_color}">${rent_paid:,.2f}</strong> of <strong>${RENT_MONTHLY:,.2f}</strong></span>
    </div>""", unsafe_allow_html=True)
    st.markdown(make_progress_bar(rent_pct, bar_color), unsafe_allow_html=True)
with c2:
    st.markdown(f"""<div style="text-align:center;padding-top:5px">
        <div style="color:{bar_color};font-size:32px;font-weight:800">{rent_pct}%</div>
    </div>""", unsafe_allow_html=True)

if rent_remaining > 0:
    st.markdown(f'<div style="margin-top:8px;color:{MUTED};font-size:13px">Next: <strong style="color:{YELLOW}">${next_rent_amount:,.2f}</strong> ({rent_label}) due in <strong style="color:{YELLOW}">{days_to_rent} days</strong></div>', unsafe_allow_html=True)


# ── DAILY SPENDING TREND ─────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>Daily Spending Trend (PNC, last 30 days)</span>", unsafe_allow_html=True)

last_30 = pnc_df[pnc_df["date"] >= pd.Timestamp(today - timedelta(days=30))]
daily = last_30[last_30["amount"] < 0].copy()
daily["abs_amount"] = daily["amount"].abs()
daily["day"] = daily["date"].dt.date
daily_totals = daily.groupby("day")["abs_amount"].sum().reset_index()
daily_totals.columns = ["Date", "Spent"]

daily_burn = daily_totals["Spent"].mean() if not daily_totals.empty else 0

if not daily_totals.empty:
    fig2 = go.Figure()
    fig2.add_trace(go.Bar(
        x=daily_totals["Date"], y=daily_totals["Spent"],
        marker_color=[RED if v > daily_burn * 1.5 else (YELLOW if v > daily_burn else GREEN) for v in daily_totals["Spent"]],
    ))
    fig2.add_hline(y=daily_burn, line_dash="dash", line_color=YELLOW,
                   annotation_text=f"Avg: ${daily_burn:.0f}/day")
    fig2.update_layout(
        plot_bgcolor=DARK_BG, paper_bgcolor=DARK_BG, font_color="#e8eaf6",
        xaxis_title="", yaxis_title="Spent ($)",
        margin=dict(l=0, r=10, t=10, b=30), height=250,
        showlegend=False,
    )
    fig2.update_xaxes(gridcolor="#2d3148")
    fig2.update_yaxes(gridcolor="#2d3148")
    st.plotly_chart(fig2, use_container_width=True)


# ── MONTH PROJECTION ────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>Month Projection (PNC)</span>", unsafe_allow_html=True)

pnc_month = pnc_df[pnc_df["date"] >= pd.Timestamp(month_start)]
month_in = pnc_month[pnc_month["amount"] > 0]["amount"].sum()
month_out = pnc_month[pnc_month["amount"] < 0]["amount"].abs().sum()
days_elapsed = max(1, (today - month_start).days + 1)
if today.month == 12:
    next_mo = today.replace(year=today.year + 1, month=1, day=1)
else:
    next_mo = today.replace(month=today.month + 1, day=1)
days_left = (next_mo - today).days
projected_spend = month_out + (daily_burn * days_left)
projected_net = (WEEKLY_NET_PAY * 4.33) - projected_spend  # ~monthly income

c1, c2, c3 = st.columns(3)
with c1:
    st.markdown(f"""<div class="metric-card">
        <div class="metric-label">SPENT SO FAR</div>
        <div class="metric-yellow">${month_out:,.2f}</div>
    </div>""", unsafe_allow_html=True)
with c2:
    st.markdown(f"""<div class="metric-card">
        <div class="metric-label">DAILY BURN</div>
        <div class="metric-yellow">${daily_burn:,.0f}/day</div>
    </div>""", unsafe_allow_html=True)
with c3:
    net_class = "metric-green" if projected_net >= 0 else "metric-red"
    net_sign = "+" if projected_net >= 0 else "-"
    st.markdown(f"""<div class="metric-card">
        <div class="metric-label">PROJECTED NET</div>
        <div class="{net_class}">{net_sign}${abs(projected_net):,.0f}</div>
    </div>""", unsafe_allow_html=True)


# ── TRANSACTION EXPLORER ─────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>Transaction Explorer</span>", unsafe_allow_html=True)

col_f1, col_f2, col_f3, col_f4 = st.columns(4)
with col_f1:
    acct_filter = st.multiselect("Account", sorted(df["account"].unique()), default=None)
with col_f2:
    cat_filter = st.multiselect("Category", sorted(df["category"].unique()), default=None)
with col_f3:
    status_filter = st.multiselect("Status", ["good", "watch", "stop", "fixed"], default=None)
with col_f4:
    min_date = df["date"].min().date()
    max_date = df["date"].max().date()
    date_range = st.date_input("Date Range", value=(max(min_date, (today - timedelta(days=90)).date()), max_date))

filtered = df.copy()
if acct_filter:
    filtered = filtered[filtered["account"].isin(acct_filter)]
if cat_filter:
    filtered = filtered[filtered["category"].isin(cat_filter)]
if status_filter:
    filtered = filtered[filtered["status"].isin(status_filter)]
if len(date_range) == 2:
    filtered = filtered[(filtered["date"].dt.date >= date_range[0]) & (filtered["date"].dt.date <= date_range[1])]

# Sort newest first
filtered = filtered.sort_values("date", ascending=False)

display_df = filtered[["date", "account", "desc", "amount", "category", "status"]].copy()
display_df["date"] = display_df["date"].dt.strftime("%m/%d/%Y")
display_df["amount"] = display_df["amount"].apply(lambda x: f"${x:,.2f}" if x >= 0 else f"-${abs(x):,.2f}")
display_df.columns = ["Date", "Account", "Description", "Amount", "Category", "Status"]

st.dataframe(
    display_df,
    use_container_width=True,
    height=400,
    column_config={
        "Status": st.column_config.TextColumn(width="small"),
        "Amount": st.column_config.TextColumn(width="small"),
        "Account": st.column_config.TextColumn(width="medium"),
    }
)

st.markdown(f'<div style="color:{MUTED};font-size:12px;margin-top:4px">Showing {len(filtered):,} of {len(df):,} transactions</div>', unsafe_allow_html=True)


# ── FOOTER ───────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"""<div style="text-align:center;color:{MUTED};font-size:12px">
    SAM Finance -- Multi-Account Dashboard<br>
    PNC x5157 | Ally Savings | CapOne Checking x7669 | CapOne CC x8521<br>
    60-Day Plan: April 7 - June 1, 2026
</div>""", unsafe_allow_html=True)
