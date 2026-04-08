"""
SAM Finance Dashboard
Multi-account personal finance tracker for Rob Stanford.
Data source: Rocket Money CSV export (all accounts in one file).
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
WEEKLY_NET_PAY = 1197.00
WEEKLY_SPENDING_CAP = 550.00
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

# Account display names
ACCT_MAP = {
    ("PNC", "5157"): "PNC Checking x5157",
    ("PNC", "5165"): "PNC Reserve x5165",
    ("Ally Bank", "0986"): "Ally Savings",
    ("Capital One", "7669"): "CapOne Chk x7669",
    ("Capital One", "8521"): "CapOne CC x8521",
    ("Capital One", "2950"): "CapOne Platinum x2950",
    ("Credit One Bank", "2219"): "Credit One x2219",
}

# Subscription keywords
KNOWN_SUBS = {
    "OPENAI": ("OpenAI ChatGPT", 20.00),
    "CHATGPT": ("OpenAI ChatGPT", 20.00),
    "CLAUDE": ("Claude/Anthropic", 20.00),
    "ANTHROPIC": ("Anthropic API", 5.00),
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
    "AMAZON PRIME": ("Amazon Prime", 3.39),
    "MICROSOFT*XBOX": ("Xbox Game Pass", 29.99),
}


# ── CSS ──────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .stApp { background-color: #0f1117; }
    .metric-card {
        background: #1a1d27; border: 1px solid #2d3148; border-radius: 12px;
        padding: 20px; text-align: center;
    }
    .metric-label { color: #7986cb; font-size: 12px; letter-spacing: 2px; text-transform: uppercase; }
    .metric-green { color: #00c853; font-size: 28px; font-weight: 800; }
    .metric-red { color: #ff1744; font-size: 28px; font-weight: 800; }
    .metric-yellow { color: #ffb300; font-size: 28px; font-weight: 800; }
    .metric-muted { color: #7986cb; font-size: 28px; font-weight: 800; }
    .metric-blue { color: #448aff; font-size: 28px; font-weight: 800; }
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
    .progress-bar-outer { background: #2d3148; border-radius: 6px; height: 14px; width: 100%; }
    .progress-bar-inner { height: 14px; border-radius: 6px; transition: width 0.3s; }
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
def classify(desc, rm_category=""):
    """Classify transaction by description. Returns (category, status)."""
    # Check custom categories first (user-defined overrides)
    custom_cat, custom_status = get_custom_category(desc)
    if custom_cat:
        return (custom_cat, custom_status)

    d = desc.upper()
    rc = rm_category.upper()

    # Income
    if "PAYROLL" in d and "ROCKET COOLING" in d: return ("Paycheck", "good")
    if rc == "INCOME":                           return ("Income", "good")

    # Internal transfers
    if "INTERNAL TRANSFERS" in rc or "SAVINGS TRANSFER" in rc:
        if "PAYACTIV" in d:                      return ("Payactiv", "stop")
        return ("Transfer", "neutral")

    # Fixed bills
    if "IPO REALTY" in d or "ZELLE TO IPO" in d: return ("Rent", "fixed")
    if "VZWRLSS" in d or "VERIZON" in d:         return ("Phone", "fixed")
    if "PROG SELECT" in d or "INS PREM" in d:    return ("Insurance", "fixed")
    if "PORTFOLIO RECOVERY" in d:                return ("Debt Payment", "fixed")
    if "ATLAS" in d or "ATLASFINANCIAL" in d:    return ("Loan Payment", "fixed")
    if "CAPITAL ONE MOBILE" in d:                return ("CC Payment", "fixed")

    # Bad habits
    if "OVERDRAFT" in d:                         return ("Bank Fees", "stop")
    if "PAYACTIV" in d:                          return ("Payactiv", "stop")
    if "SEZZLE" in d:                            return ("Buy Now Pay Later", "stop")
    if "DUNKIN" in d:                            return ("Coffee/Dunkin", "stop")
    if "WAWA" in d:                              return ("Food & Coffee", "stop")
    if "7-ELEVEN" in d:                          return ("Food & Coffee", "stop")
    if "WENDYS" in d or "MCDONALD" in d:         return ("Fast Food", "stop")
    if "CHICK-FIL" in d or "DAIRY QUEEN" in d:   return ("Fast Food", "stop")
    if "SUBWAY" in d:                            return ("Fast Food", "stop")
    if "PIZZA" in d or "DOMINO" in d:            return ("Fast Food", "stop")
    if "LIQUOR" in d or "PAPPY" in d:            return ("Alcohol", "stop")
    if "CIRCLE C" in d:                          return ("Alcohol", "stop")
    if "OLD TOWN WINE" in d:                     return ("Alcohol", "stop")
    if "CASA AMIGOS" in d:                       return ("Dining Out", "stop")
    if "PLAYST" in d or "PLAYSTATION" in d:      return ("Gaming", "stop")

    # Watch categories
    if "PUBLIX" in d:                            return ("Groceries", "watch")
    if "WALMART" in d or "WAL-MART" in d:        return ("Groceries", "watch")
    if "WINN-DIXIE" in d or "WINN DIXIE" in d:   return ("Groceries", "watch")
    if "COSTCO" in d or "SAMS CLUB" in d:        return ("Groceries", "watch")
    if "AMAZON.COM" in d or "AMZN MKTP" in d:    return ("Shopping: Amazon", "watch")
    if "RACETRAC" in d or "SHELL" in d or "BP " in d or "MARATHON" in d: return ("Gas", "watch")
    if "UBER" in d:                              return ("Rideshare", "watch")
    if "BEALLS" in d:                            return ("Shopping", "watch")
    if "HOME DEPOT" in d:                        return ("Home Improvement", "watch")
    if "HARBOR FREIGHT" in d:                    return ("Home Improvement", "watch")
    if "WALGREENS" in d or "CVS" in d:           return ("Pharmacy", "watch")
    if "MIDWAYUSA" in d:                         return ("Shopping", "watch")
    if "ZELLE TO" in d or "ZEL TO" in d:         return ("Zelle Sent", "watch")
    if "ZELLE FROM" in d or "ZEL FROM" in d:     return ("Zelle Received", "good")
    if "SERVICE CHARGE" in d:                    return ("Bank Fees", "stop")

    # Subscriptions
    for key in KNOWN_SUBS:
        if key in d:
            return ("Subscription", "stop")

    # Use Rocket Money category as fallback
    if "DINING" in rc:                           return ("Dining Out", "stop")
    if "GROCERIES" in rc:                        return ("Groceries", "watch")
    if "ENTERTAINMENT" in rc:                    return ("Entertainment", "watch")
    if "SHOPPING" in rc:                         return ("Shopping", "watch")
    if "GAS" in rc or "AUTO" in rc:              return ("Auto/Gas", "watch")
    if "LOAN" in rc:                             return ("Loan Payment", "fixed")
    if "CREDIT CARD" in rc:                      return ("CC Payment", "fixed")

    return ("Other", "watch")


def is_sub(desc):
    d = desc.upper()
    for key in KNOWN_SUBS:
        if key in d:
            return KNOWN_SUBS[key]
    return None


def status_color(status):
    return {"good": GREEN, "watch": YELLOW, "stop": RED, "fixed": MUTED, "neutral": MUTED}.get(status, MUTED)


def status_label(status):
    return {"good": "GOOD", "watch": "WATCH", "stop": "STOP", "fixed": "FIXED", "neutral": ""}.get(status, "")


def make_progress_bar(pct, color):
    pct = min(100, max(0, int(pct)))
    return f'<div class="progress-bar-outer"><div class="progress-bar-inner" style="background:{color};width:{pct}%"></div></div>'


def get_account_name(institution, acct_num):
    return ACCT_MAP.get((institution, acct_num), f"{institution} x{acct_num}")


# ── CONFIG + SESSION STATE ───────────────────────────────────────────────────
DATA_DIR = Path(__file__).parent / "data"


def load_config():
    """Load persistent config (bills, custom categories, user labels)."""
    config_path = DATA_DIR / "config.json"
    if config_path.exists():
        with open(config_path, encoding="utf-8") as f:
            return json.load(f)
    return {"custom_categories": {}, "bills": [], "user_labels": {}}


def init_session_state():
    """Initialize session state from config file."""
    if "config_loaded" not in st.session_state:
        cfg = load_config()
        st.session_state.custom_categories = cfg.get("custom_categories", {})
        st.session_state.bills = cfg.get("bills", [])
        st.session_state.user_labels = cfg.get("user_labels", {})
        st.session_state.config_loaded = True


init_session_state()


def get_custom_category(desc):
    """Check if description matches a user-defined custom category."""
    d = desc.upper()
    for keyword, cat_info in st.session_state.custom_categories.items():
        if keyword.upper() in d:
            return cat_info.get("category"), cat_info.get("status", "watch")
    # Check user_labels (exact description match)
    if desc in st.session_state.user_labels:
        info = st.session_state.user_labels[desc]
        return info.get("category"), info.get("status", "watch")
    return None, None


def get_all_categories():
    """Get all known categories including custom ones."""
    base = sorted(set([
        "Paycheck", "Income", "Transfer", "Rent", "Phone", "Insurance",
        "Debt Payment", "Loan Payment", "CC Payment", "Bank Fees", "Payactiv",
        "Buy Now Pay Later", "Coffee/Dunkin", "Food & Coffee", "Fast Food",
        "Alcohol", "Dining Out", "Gaming", "Groceries", "Shopping: Amazon",
        "Gas", "Rideshare", "Shopping", "Home Improvement", "Pharmacy",
        "Zelle Sent", "Zelle Received", "Subscription", "Entertainment",
        "Auto/Gas", "Other",
    ]))
    custom = set()
    for info in st.session_state.custom_categories.values():
        custom.add(info.get("category", ""))
    for info in st.session_state.user_labels.values():
        custom.add(info.get("category", ""))
    return sorted(set(base) | custom - {""})


def get_config_json():
    """Export current session config as JSON string."""
    cfg = {
        "custom_categories": st.session_state.custom_categories,
        "bills": st.session_state.bills,
        "user_labels": st.session_state.user_labels,
    }
    return json.dumps(cfg, indent=2)


def days_until_due(due_day, frequency="monthly"):
    """Calculate days until a bill is due."""
    today_local = datetime.now()
    if frequency == "weekly":
        # due_day = day of week (0=Mon, 6=Sun) or just return 7
        return 7
    # Monthly
    current_month_due = today_local.replace(day=min(due_day, 28))
    if current_month_due.date() >= today_local.date():
        return (current_month_due - today_local).days
    # Next month
    if today_local.month == 12:
        next_due = today_local.replace(year=today_local.year + 1, month=1, day=min(due_day, 28))
    else:
        next_due = today_local.replace(month=today_local.month + 1, day=min(due_day, 28))
    return (next_due - today_local).days


# ── DATA LOADING ─────────────────────────────────────────────────────────────
@st.cache_data
def load_rocket_money(path):
    """Load all transactions from a Rocket Money CSV export.
    Sign convention: RM uses positive=outflow, negative=inflow.
    We normalize to: negative=outflow, positive=inflow (standard accounting).
    """
    txns = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                d = datetime.strptime(row["Date"].strip(), "%Y-%m-%d")
            except (ValueError, KeyError):
                continue

            try:
                raw_amt = float(row.get("Amount", "0") or "0")
            except ValueError:
                continue

            # Flip sign: RM positive=spending, we want positive=income
            amount = -raw_amt

            desc = row.get("Description", row.get("Name", "")).strip()
            if not desc:
                desc = row.get("Name", "").strip()

            institution = row.get("Institution Name", "").strip()
            acct_num = row.get("Account Number", "").strip()
            acct_type = row.get("Account Type", "").strip()
            rm_category = row.get("Category", "").strip()
            account = get_account_name(institution, acct_num)

            cat, status = classify(desc, rm_category)

            txns.append({
                "date": d,
                "amount": amount,
                "desc": desc,
                "category": cat,
                "status": status,
                "account": account,
                "institution": institution,
                "acct_num": acct_num,
                "acct_type": acct_type,
                "rm_category": rm_category,
            })
    return txns


# Try bundled data first, allow upload override
rm_path = DATA_DIR / "rocket_money.csv"
txns = []
if rm_path.exists():
    txns = load_rocket_money(str(rm_path))


# ── SIDEBAR ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### SAM Finance")
    st.markdown(f"<span style='color:{MUTED}'>Powered by Rocket Money</span>", unsafe_allow_html=True)
    st.markdown("---")

    # Upload new export
    st.markdown(f"<span class='section-header'>Update Data</span>", unsafe_allow_html=True)
    uploaded = st.file_uploader("Drop Rocket Money CSV", type=["csv"])
    if uploaded:
        content = uploaded.read().decode("utf-8")
        import tempfile, os
        tmp = os.path.join(tempfile.gettempdir(), "rm_upload.csv")
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(content)
        txns = load_rocket_money(tmp)
        st.success(f"Loaded {len(txns):,} transactions from upload")

    st.markdown("---")

    # Data summary
    if txns:
        accounts = {}
        for t in txns:
            accounts[t["account"]] = accounts.get(t["account"], 0) + 1

        st.markdown(f"<span class='section-header'>Accounts ({len(accounts)})</span>", unsafe_allow_html=True)
        for acct, count in sorted(accounts.items(), key=lambda x: -x[1]):
            st.markdown(f"<span style='color:#e8eaf6;font-size:13px'>{acct}: **{count:,}**</span>", unsafe_allow_html=True)
        st.markdown(f"<br><span style='color:{MUTED};font-size:12px'>Total: **{len(txns):,}** transactions</span>", unsafe_allow_html=True)

    st.markdown("---")

    # Config management
    st.markdown(f"<span class='section-header'>Settings</span>", unsafe_allow_html=True)
    config_upload = st.file_uploader("Upload config.json", type=["json"], key="config_upload")
    if config_upload:
        try:
            cfg = json.loads(config_upload.read().decode("utf-8"))
            st.session_state.custom_categories = cfg.get("custom_categories", {})
            st.session_state.bills = cfg.get("bills", [])
            st.session_state.user_labels = cfg.get("user_labels", {})
            st.success("Config loaded!")
        except Exception as e:
            st.error(f"Bad config: {e}")

    st.download_button(
        "Download Config",
        data=get_config_json(),
        file_name="config.json",
        mime="application/json",
        help="Save your custom categories and bills. Drop this in data/ folder to persist.",
    )

    st.markdown("---")
    st.markdown(f"<span style='color:{MUTED};font-size:11px'>Export from Rocket Money weekly for fresh data</span>", unsafe_allow_html=True)


# ── EMPTY STATE ──────────────────────────────────────────────────────────────
if not txns:
    st.markdown("""
    <div style="text-align:center; padding:100px 20px;">
        <div style="font-size:48px; margin-bottom:20px;">$</div>
        <h2 style="color:#7986cb;">SAM Finance Dashboard</h2>
        <p style="color:#e8eaf6;">Drop a Rocket Money CSV export to get started.</p>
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

# Account-specific DataFrames
pnc_df = df[df["account"] == "PNC Checking x5157"]
ally_df = df[df["account"] == "Ally Savings"]
cc_df = df[df["account"] == "CapOne CC x8521"]
chk_df = df[df["account"] == "CapOne Chk x7669"]

# PNC spending (the main account) - exclude transfers and income
pnc_spending = pnc_df[(pnc_df["amount"] < 0) & (~pnc_df["category"].isin(["Transfer", "Paycheck", "Income"]))]


# ── 60-DAY PLAN TRACKER ─────────────────────────────────────────────────────
st.markdown(f"<span class='section-header'>60-Day Plan -- April 7 to June 1, 2026</span>", unsafe_allow_html=True)

plan_days_total = (PLAN_END - PLAN_START).days
plan_days_elapsed = max(0, (today - PLAN_START).days)
plan_week = min(8, max(1, (plan_days_elapsed // 7) + 1))
plan_pct = min(100, int((plan_days_elapsed / plan_days_total) * 100))

# Ally savings balance (cumulative from transactions)
ally_balance = ally_df["amount"].sum() if not ally_df.empty else 0
ally_pct = min(100, int((max(0, ally_balance) / ALLY_SAVINGS_TARGET) * 100))

# Payactiv detection since plan start
plan_df = pnc_df[pnc_df["date"] >= pd.Timestamp(PLAN_START)]
payactiv_rows = plan_df[plan_df["desc"].str.upper().str.contains("PAYACTIV", na=False)]
payactiv_free = len(payactiv_rows) == 0

# Weekly discretionary spending (PNC, last 7 days, exclude fixed/transfers/income)
week_pnc = pnc_df[(pnc_df["date"] >= pd.Timestamp(week_ago)) & (pnc_df["amount"] < 0)]
week_disc = week_pnc[~week_pnc["status"].isin(["fixed", "neutral"])]
week_spend = week_disc["amount"].abs().sum()

# Cards
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f'<div class="metric-card"><div class="metric-label">WEEK</div><div class="metric-blue">{plan_week} of 8</div></div>', unsafe_allow_html=True)
with c2:
    ally_color = GREEN if ally_balance >= 500 else (YELLOW if ally_balance > 0 else RED)
    st.markdown(f'<div class="metric-card"><div class="metric-label">ALLY SAVINGS</div><div style="color:{ally_color};font-size:28px;font-weight:800">${max(0, ally_balance):,.2f}</div><div style="color:{MUTED};font-size:11px">of $2,000 goal</div></div>', unsafe_allow_html=True)
with c3:
    cap_color = GREEN if week_spend <= WEEKLY_SPENDING_CAP * 0.8 else (YELLOW if week_spend <= WEEKLY_SPENDING_CAP else RED)
    st.markdown(f'<div class="metric-card"><div class="metric-label">WEEKLY SPEND</div><div style="color:{cap_color};font-size:28px;font-weight:800">${week_spend:,.0f}</div><div style="color:{MUTED};font-size:11px">of $550 cap</div></div>', unsafe_allow_html=True)
with c4:
    pa_color = GREEN if payactiv_free else RED
    pa_text = "CLEAN" if payactiv_free else "USED"
    st.markdown(f'<div class="metric-card"><div class="metric-label">PAYACTIV</div><div style="color:{pa_color};font-size:28px;font-weight:800">{pa_text}</div><div style="color:{MUTED};font-size:11px">since Apr 7</div></div>', unsafe_allow_html=True)

# Progress bars
col_p1, col_p2 = st.columns(2)
with col_p1:
    st.markdown(f"<span style='color:{MUTED};font-size:11px'>PLAN PROGRESS ({plan_pct}%)</span>", unsafe_allow_html=True)
    st.markdown(make_progress_bar(plan_pct, BLUE), unsafe_allow_html=True)
with col_p2:
    st.markdown(f"<span style='color:{MUTED};font-size:11px'>SAVINGS GOAL ({ally_pct}%)</span>", unsafe_allow_html=True)
    st.markdown(make_progress_bar(ally_pct, GREEN if ally_pct >= 25 else (YELLOW if ally_pct > 0 else RED)), unsafe_allow_html=True)

# Three rules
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
rent_txns = month_pnc[(month_pnc["amount"] < 0) & (month_pnc["desc"].str.upper().str.contains("IPO REALTY|ZELLE TO IPO", na=False, regex=True))]
rent_paid = rent_txns["amount"].abs().sum()
rent_remaining = max(0, RENT_MONTHLY - rent_paid)
day = today.day
if day <= 5:
    days_to_rent = (today.replace(day=5) - today).days
    next_rent_amount, rent_label = RENT_PAYMENT_1, "1st payment"
elif day <= 15:
    days_to_rent = (today.replace(day=15) - today).days
    next_rent_amount, rent_label = RENT_PAYMENT_2, "2nd payment"
else:
    next_mo = today.replace(month=today.month + 1, day=5) if today.month < 12 else today.replace(year=today.year + 1, month=1, day=5)
    days_to_rent = (next_mo - today).days
    next_rent_amount, rent_label = RENT_PAYMENT_1, "1st payment (next month)"

if rent_remaining > 0 and days_to_rent <= 10:
    st.markdown(f'<div class="action-red">PAY RENT: ${rent_remaining:,.0f} due in {days_to_rent} days ({rent_label})</div>', unsafe_allow_html=True)
elif rent_remaining == 0:
    st.markdown(f'<div class="action-green">RENT PAID for {today.strftime("%B")}</div>', unsafe_allow_html=True)

# Payactiv
if not payactiv_free:
    st.markdown(f'<div class="action-red">PAYACTIV USED since plan start -- STOP.</div>', unsafe_allow_html=True)
elif plan_days_elapsed >= 3:
    st.markdown(f'<div class="action-green">PAYACTIV FREE for {plan_days_elapsed} days</div>', unsafe_allow_html=True)

# Weekly budget
if week_spend > WEEKLY_SPENDING_CAP:
    over = week_spend - WEEKLY_SPENDING_CAP
    st.markdown(f'<div class="action-red">OVER BUDGET: ${over:,.0f} over $550 weekly cap</div>', unsafe_allow_html=True)
elif week_spend > WEEKLY_SPENDING_CAP * 0.8:
    remaining = WEEKLY_SPENDING_CAP - week_spend
    st.markdown(f'<div class="action-yellow">BUDGET WARNING: ${remaining:,.0f} left this week</div>', unsafe_allow_html=True)
else:
    remaining = WEEKLY_SPENDING_CAP - week_spend
    st.markdown(f'<div class="action-green">ON BUDGET: ${remaining:,.0f} left this week</div>', unsafe_allow_html=True)

# Ally leak check
ally_withdrawals_since_plan = ally_df[(ally_df["date"] >= pd.Timestamp(PLAN_START)) & (ally_df["amount"] < 0)]
if not ally_withdrawals_since_plan.empty:
    leak = ally_withdrawals_since_plan["amount"].abs().sum()
    st.markdown(f'<div class="action-red">ALLY LEAK: ${leak:,.0f} withdrawn since plan start. BLACK HOLE RULE BROKEN.</div>', unsafe_allow_html=True)


# ── BILL TRACKER ─────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>Bill Tracker</span>", unsafe_allow_html=True)

if st.session_state.bills:
    # Sort by days until due
    bill_rows = []
    for bill in st.session_state.bills:
        dtd = days_until_due(bill["due_day"], bill.get("frequency", "monthly"))
        bill_rows.append({**bill, "days_left": dtd})
    bill_rows.sort(key=lambda x: x["days_left"])

    # Show bills in columns
    for bill in bill_rows:
        dtd = bill["days_left"]
        if dtd <= 3:
            color, icon = RED, "!!"
        elif dtd <= 7:
            color, icon = YELLOW, "!"
        else:
            color, icon = GREEN, ""

        freq_label = "weekly" if bill.get("frequency") == "weekly" else f"due {bill['due_day']}th"

        st.markdown(
            f'<div style="display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-bottom:1px solid #2d3148">'
            f'<span style="color:#e8eaf6;font-weight:600">{icon} {bill["name"]}</span>'
            f'<span style="display:flex;gap:16px;align-items:center">'
            f'<span style="color:{MUTED};font-size:12px">{freq_label}</span>'
            f'<span style="color:{RED};font-weight:700">${bill["amount"]:,.2f}</span>'
            f'<span style="color:{color};font-weight:800;font-size:16px;min-width:80px;text-align:right">{dtd} days</span>'
            f'</span></div>',
            unsafe_allow_html=True
        )

    # Total monthly bills
    monthly_total = sum(b["amount"] for b in st.session_state.bills if b.get("frequency") != "weekly")
    weekly_total = sum(b["amount"] for b in st.session_state.bills if b.get("frequency") == "weekly")
    total_mo = monthly_total + (weekly_total * 4.33)
    st.markdown(f'<div style="margin-top:12px;color:{MUTED};font-size:13px">Total fixed monthly: <strong style="color:{RED}">${total_mo:,.0f}/mo</strong></div>', unsafe_allow_html=True)

# Add new bill
with st.expander("Add / Edit Bills"):
    col_b1, col_b2, col_b3, col_b4 = st.columns([3, 1, 1, 1])
    with col_b1:
        new_bill_name = st.text_input("Bill name", key="new_bill_name")
    with col_b2:
        new_bill_amount = st.number_input("Amount", min_value=0.0, step=1.0, key="new_bill_amount")
    with col_b3:
        new_bill_day = st.number_input("Due day", min_value=1, max_value=31, value=1, key="new_bill_day")
    with col_b4:
        new_bill_freq = st.selectbox("Frequency", ["monthly", "weekly"], key="new_bill_freq")

    if st.button("Add Bill", key="add_bill_btn"):
        if new_bill_name and new_bill_amount > 0:
            st.session_state.bills.append({
                "name": new_bill_name,
                "amount": new_bill_amount,
                "due_day": new_bill_day,
                "frequency": new_bill_freq,
                "account": "PNC Checking x5157",
            })
            st.success(f"Added: {new_bill_name}")
            st.rerun()

    # Remove bills
    if st.session_state.bills:
        remove_bill = st.selectbox(
            "Remove a bill",
            ["(none)"] + [b["name"] for b in st.session_state.bills],
            key="remove_bill_select",
        )
        if remove_bill != "(none)" and st.button("Remove", key="remove_bill_btn"):
            st.session_state.bills = [b for b in st.session_state.bills if b["name"] != remove_bill]
            st.success(f"Removed: {remove_bill}")
            st.rerun()


# ── PAYCHECK PLANNER ─────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>Paycheck Planner -- What To Set Aside</span>", unsafe_allow_html=True)

# Calculate what's due in the next 7 days (before next paycheck)
upcoming_bills = []
for bill in st.session_state.bills:
    dtd = days_until_due(bill["due_day"], bill.get("frequency", "monthly"))
    if dtd <= 7:
        upcoming_bills.append({**bill, "days_left": dtd})

upcoming_bills.sort(key=lambda x: x["days_left"])

# Weekly auto-splits (always deducted from paycheck)
auto_splits = [
    ("Ally Savings (auto)", 100.00),
    ("CapOne Checking (auto)", 46.16),
]

total_set_aside = sum(b["amount"] for b in upcoming_bills) + sum(a[1] for a in auto_splits)
discretionary = WEEKLY_NET_PAY - total_set_aside

c1, c2, c3 = st.columns(3)
with c1:
    st.markdown(f'<div class="metric-card"><div class="metric-label">WEEKLY PAY</div><div class="metric-green">${WEEKLY_NET_PAY:,.0f}</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown(f'<div class="metric-card"><div class="metric-label">SET ASIDE</div><div class="metric-red">${total_set_aside:,.0f}</div></div>', unsafe_allow_html=True)
with c3:
    disc_color = GREEN if discretionary >= WEEKLY_SPENDING_CAP else (YELLOW if discretionary > 0 else RED)
    st.markdown(f'<div class="metric-card"><div class="metric-label">LEFT TO SPEND</div><div style="color:{disc_color};font-size:28px;font-weight:800">${discretionary:,.0f}</div></div>', unsafe_allow_html=True)

# Breakdown
st.markdown("<br>", unsafe_allow_html=True)
st.markdown(f"<span style='color:{MUTED};font-size:12px;letter-spacing:1px'>BREAKDOWN FOR THIS WEEK</span>", unsafe_allow_html=True)

for name, amt in auto_splits:
    st.markdown(f'<div style="display:flex;justify-content:space-between;padding:4px 0;border-bottom:1px solid #2d3148"><span style="color:{MUTED}">{name}</span><span style="color:{RED};font-weight:600">${amt:,.2f}</span></div>', unsafe_allow_html=True)

if upcoming_bills:
    for bill in upcoming_bills:
        st.markdown(f'<div style="display:flex;justify-content:space-between;padding:4px 0;border-bottom:1px solid #2d3148"><span style="color:#e8eaf6">{bill["name"]} <span style="color:{YELLOW};font-size:11px">({bill["days_left"]}d)</span></span><span style="color:{RED};font-weight:600">${bill["amount"]:,.2f}</span></div>', unsafe_allow_html=True)
else:
    st.markdown(f'<div style="color:{GREEN};padding:4px 0">No bills due before next paycheck</div>', unsafe_allow_html=True)

st.markdown(f'<div style="display:flex;justify-content:space-between;padding:8px 0;margin-top:4px"><span style="color:#e8eaf6;font-weight:800">TOTAL SET ASIDE</span><span style="color:{RED};font-weight:800;font-size:16px">${total_set_aside:,.2f}</span></div>', unsafe_allow_html=True)

if discretionary < WEEKLY_SPENDING_CAP:
    gap = WEEKLY_SPENDING_CAP - discretionary
    st.markdown(f'<div class="action-yellow">Your $550 cap is tight this week -- only ${discretionary:,.0f} available after bills</div>', unsafe_allow_html=True)


# ── ALL ACCOUNTS OVERVIEW ────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>All Accounts</span>", unsafe_allow_html=True)

acct_cards = [
    ("PNC Checking x5157", pnc_df),
    ("Ally Savings", ally_df),
    ("CapOne Chk x7669", chk_df),
    ("CapOne CC x8521", cc_df),
]

cols = st.columns(len(acct_cards))
for i, (name, adf) in enumerate(acct_cards):
    with cols[i]:
        recent = adf[adf["date"] >= pd.Timestamp(today - timedelta(days=30))]
        money_in = recent[recent["amount"] > 0]["amount"].sum()
        money_out = recent[recent["amount"] < 0]["amount"].abs().sum()
        net = money_in - money_out
        net_color = GREEN if net >= 0 else RED
        net_sign = "+" if net >= 0 else "-"
        st.markdown(f"""<div class="account-card">
            <div class="account-name">{name}</div>
            <div style="color:{GREEN};font-size:14px">+${money_in:,.0f} in</div>
            <div style="color:{RED};font-size:14px">-${money_out:,.0f} out</div>
            <div style="color:{net_color};font-size:18px;font-weight:800;margin-top:4px">{net_sign}${abs(net):,.0f} net</div>
        </div>""", unsafe_allow_html=True)


# ── ALLY SAVINGS HEALTH ──────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>Ally Savings Health</span>", unsafe_allow_html=True)

col_ally1, col_ally2 = st.columns([2, 1])
with col_ally1:
    ally_sorted = ally_df.sort_values("date").copy()
    if not ally_sorted.empty:
        ally_sorted["cumulative"] = ally_sorted["amount"].cumsum()
        fig_ally = go.Figure()
        fig_ally.add_trace(go.Scatter(
            x=ally_sorted["date"], y=ally_sorted["cumulative"],
            mode="lines+markers",
            line=dict(color=GREEN, width=2),
            marker=dict(color=[GREEN if a >= 0 else RED for a in ally_sorted["amount"]], size=8),
            fill="tozeroy", fillcolor="rgba(0,200,83,0.1)",
        ))
        fig_ally.add_hline(y=2000, line_dash="dash", line_color=BLUE,
                          annotation_text="$2,000 goal", annotation_position="top left")
        fig_ally.update_layout(
            plot_bgcolor=DARK_BG, paper_bgcolor=DARK_BG, font_color="#e8eaf6",
            xaxis_title="", yaxis_title="Balance ($)",
            margin=dict(l=0, r=10, t=10, b=30), height=250, showlegend=False,
        )
        fig_ally.update_xaxes(gridcolor="#2d3148")
        fig_ally.update_yaxes(gridcolor="#2d3148")
        st.plotly_chart(fig_ally, use_container_width=True)

with col_ally2:
    ally_in = ally_df[ally_df["amount"] > 0]["amount"].sum()
    ally_out = ally_df[ally_df["amount"] < 0]["amount"].abs().sum()
    leak_pct = int((ally_out / ally_in * 100)) if ally_in > 0 else 0
    leak_color = RED if leak_pct > 50 else (YELLOW if leak_pct > 20 else GREEN)
    st.markdown(f'<div class="metric-card" style="margin-bottom:8px"><div class="metric-label">TOTAL IN</div><div class="metric-green">${ally_in:,.2f}</div></div>', unsafe_allow_html=True)
    st.markdown(f'<div class="metric-card" style="margin-bottom:8px"><div class="metric-label">TOTAL OUT</div><div class="metric-red">${ally_out:,.2f}</div></div>', unsafe_allow_html=True)
    st.markdown(f'<div class="metric-card"><div class="metric-label">LEAK RATE</div><div style="color:{leak_color};font-size:28px;font-weight:800">{leak_pct}%</div></div>', unsafe_allow_html=True)


# ── WEEKLY SPENDING vs $550 CAP ──────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>Weekly Spending vs $550 Cap</span>", unsafe_allow_html=True)

week_data = []
for w in range(8):
    wk_end = today - timedelta(days=7 * w)
    wk_start = wk_end - timedelta(days=7)
    wk_pnc = pnc_df[(pnc_df["date"] >= pd.Timestamp(wk_start)) & (pnc_df["date"] < pd.Timestamp(wk_end)) & (pnc_df["amount"] < 0)]
    wk_disc = wk_pnc[~wk_pnc["status"].isin(["fixed", "neutral"])]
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
    fig_wk.add_hline(y=WEEKLY_SPENDING_CAP, line_dash="dash", line_color=RED, annotation_text="$550 cap")
    fig_wk.update_layout(
        plot_bgcolor=DARK_BG, paper_bgcolor=DARK_BG, font_color="#e8eaf6",
        xaxis_title="Week starting", yaxis_title="Discretionary ($)",
        margin=dict(l=0, r=10, t=10, b=30), height=250, showlegend=False,
    )
    fig_wk.update_xaxes(gridcolor="#2d3148")
    fig_wk.update_yaxes(gridcolor="#2d3148")
    st.plotly_chart(fig_wk, use_container_width=True)


# ── SPENDING BREAKDOWN (This Week) ──────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>Where Your Money Went This Week (All Accounts)</span>", unsafe_allow_html=True)

all_week = df[(df["date"] >= pd.Timestamp(week_ago)) & (df["amount"] < 0) & (~df["category"].isin(["Transfer", "Paycheck", "Income"]))].copy()
if not all_week.empty:
    all_week["abs_amount"] = all_week["amount"].abs()
    cat_totals = all_week.groupby(["category", "status"])["abs_amount"].sum().reset_index()
    cat_totals = cat_totals.sort_values("abs_amount", ascending=False)

    col_chart, col_table = st.columns([1, 1])
    with col_chart:
        color_map = {row["category"]: status_color(row["status"]) for _, row in cat_totals.iterrows()}
        fig = px.bar(cat_totals, x="abs_amount", y="category", orientation="h",
                     color="category", color_discrete_map=color_map)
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
                f'</div>', unsafe_allow_html=True)
else:
    st.markdown(f'<div style="color:{MUTED}">No spending this week.</div>', unsafe_allow_html=True)


# ── SUBSCRIPTIONS (ALL ACCOUNTS) ────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>All Subscriptions</span>", unsafe_allow_html=True)

recent_60d = df[(df["date"] >= pd.Timestamp(today - timedelta(days=60))) & (df["amount"] < 0)]
subs_found = {}
for _, row in recent_60d.iterrows():
    s = is_sub(row["desc"])
    if s:
        name, _ = s
        if name not in subs_found:
            subs_found[name] = {"total": 0, "account": row["account"], "count": 0}
        subs_found[name]["total"] += abs(row["amount"])
        subs_found[name]["count"] += 1

if subs_found:
    sub_monthly = {name: {"monthly": info["total"] / 2, "account": info["account"]} for name, info in subs_found.items()}
    sub_total_mo = sum(v["monthly"] for v in sub_monthly.values())

    st.markdown(f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px"><span style="color:#e8eaf6">Estimated Monthly: <strong style="color:{RED}">${sub_total_mo:,.2f}/mo</strong></span><span style="color:{RED};font-size:13px">That\'s <strong>${sub_total_mo*12:,.0f}/year</strong></span></div>', unsafe_allow_html=True)

    for name, info in sorted(sub_monthly.items(), key=lambda x: -x[1]["monthly"]):
        acct_badge = f'<span style="background:#2d3148;color:{MUTED};padding:2px 6px;border-radius:6px;font-size:10px;margin-left:8px">{info["account"]}</span>'
        st.markdown(
            f'<div style="display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid #2d3148">'
            f'<span style="color:#e8eaf6">{name}{acct_badge}</span>'
            f'<span style="color:{RED};font-weight:600">~${info["monthly"]:,.2f}/mo</span></div>',
            unsafe_allow_html=True)


# ── FLAG & FIX: UNCATEGORIZED TRANSACTIONS ──────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>Flag & Fix -- Uncategorized Spending</span>", unsafe_allow_html=True)

# Find "Other" category transactions from last 90 days
other_txns = df[
    (df["category"] == "Other") &
    (df["amount"] < 0) &
    (df["date"] >= pd.Timestamp(today - timedelta(days=90)))
].sort_values("date", ascending=False)

if not other_txns.empty:
    other_count = len(other_txns)
    other_total = other_txns["amount"].abs().sum()
    st.markdown(
        f'<div class="action-yellow">{other_count} uncategorized transactions totaling ${other_total:,.2f} in the last 90 days</div>',
        unsafe_allow_html=True
    )

    # Get all available categories for dropdown
    all_cats = get_all_categories()
    status_options = ["watch", "stop", "good", "fixed"]

    with st.expander(f"Categorize {other_count} transactions", expanded=False):
        # Show up to 20 uncategorized transactions for labeling
        for idx, (_, row) in enumerate(other_txns.head(20).iterrows()):
            desc_short = row["desc"][:60]
            amt = abs(row["amount"])
            dt = row["date"].strftime("%m/%d")

            st.markdown(
                f'<div style="color:#e8eaf6;font-size:13px;padding:4px 0">'
                f'<strong>{dt}</strong> | ${amt:,.2f} | {desc_short}'
                f'</div>', unsafe_allow_html=True
            )

            col_cat, col_status, col_save = st.columns([3, 1, 1])
            with col_cat:
                # Dropdown with existing categories + option to type new one
                selected_cat = st.selectbox(
                    "Category",
                    ["(skip)"] + all_cats + ["-- New Category --"],
                    key=f"cat_{idx}",
                    label_visibility="collapsed",
                )
            with col_status:
                selected_status = st.selectbox(
                    "Status",
                    status_options,
                    key=f"status_{idx}",
                    label_visibility="collapsed",
                )
            with col_save:
                if st.button("Save", key=f"save_{idx}"):
                    cat_to_save = selected_cat
                    if selected_cat == "-- New Category --":
                        # They need to type the new category name
                        st.warning("Type new category below first")
                    elif selected_cat != "(skip)":
                        # Extract a keyword from the description for future matching
                        # Use the first meaningful word (skip common prefixes)
                        words = row["desc"].upper().split()
                        keyword = words[0] if words else row["desc"].upper()
                        # Skip generic prefixes
                        for w in words:
                            if w not in ("RECURRING", "DEBIT", "CARD", "PURCHASE", "VIS", "ACH", "WEB", "POS", "PIN"):
                                keyword = w
                                break

                        st.session_state.custom_categories[keyword] = {
                            "category": cat_to_save,
                            "status": selected_status,
                        }
                        # Also save exact description label
                        st.session_state.user_labels[row["desc"]] = {
                            "category": cat_to_save,
                            "status": selected_status,
                        }
                        st.success(f"Saved: '{keyword}' -> {cat_to_save}")
                        st.rerun()

        # New category input
        st.markdown("---")
        col_new1, col_new2 = st.columns([2, 1])
        with col_new1:
            new_cat_name = st.text_input("Create new category", key="new_cat_input", placeholder="e.g., Pet Supplies")
        with col_new2:
            new_cat_status = st.selectbox("Status", status_options, key="new_cat_status_input")
        if new_cat_name:
            st.markdown(f'<div style="color:{GREEN};font-size:12px">New category "{new_cat_name}" available in dropdowns above. Select it and click Save.</div>', unsafe_allow_html=True)
            if new_cat_name not in all_cats:
                # Temporarily add to session for the dropdown to pick up on rerun
                st.session_state.custom_categories[f"__TEMP_{new_cat_name}"] = {
                    "category": new_cat_name,
                    "status": new_cat_status,
                }

        if other_count > 20:
            st.markdown(f'<div style="color:{MUTED};font-size:12px">Showing 20 of {other_count}. Categorize these and more will appear.</div>', unsafe_allow_html=True)
else:
    st.markdown(f'<div class="action-green">All transactions categorized -- nice work</div>', unsafe_allow_html=True)


# ── RENT STATUS ──────────────────────────────────────────────────────────────
st.markdown("---")
month_name = today.strftime("%B")
st.markdown(f"<span class='section-header'>Rent Status -- {month_name}</span>", unsafe_allow_html=True)

rent_pct = min(100, int((rent_paid / RENT_MONTHLY) * 100)) if RENT_MONTHLY > 0 else 0
bar_color = GREEN if rent_pct == 100 else (YELLOW if rent_pct >= 50 else RED)

c1, c2 = st.columns([3, 1])
with c1:
    st.markdown(f'<div style="margin-bottom:8px"><span style="color:#e8eaf6">Paid: <strong style="color:{bar_color}">${rent_paid:,.2f}</strong> of <strong>${RENT_MONTHLY:,.2f}</strong></span></div>', unsafe_allow_html=True)
    st.markdown(make_progress_bar(rent_pct, bar_color), unsafe_allow_html=True)
with c2:
    st.markdown(f'<div style="text-align:center;padding-top:5px"><div style="color:{bar_color};font-size:32px;font-weight:800">{rent_pct}%</div></div>', unsafe_allow_html=True)

if rent_remaining > 0:
    st.markdown(f'<div style="margin-top:8px;color:{MUTED};font-size:13px">Next: <strong style="color:{YELLOW}">${next_rent_amount:,.2f}</strong> ({rent_label}) due in <strong style="color:{YELLOW}">{days_to_rent} days</strong></div>', unsafe_allow_html=True)


# ── DAILY SPENDING TREND ─────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>Daily Spending Trend (All Accounts, 30 days)</span>", unsafe_allow_html=True)

last_30 = df[(df["date"] >= pd.Timestamp(today - timedelta(days=30))) & (df["amount"] < 0) & (~df["category"].isin(["Transfer", "Paycheck", "Income"]))].copy()
last_30["abs_amount"] = last_30["amount"].abs()
last_30["day"] = last_30["date"].dt.date
daily_totals = last_30.groupby("day")["abs_amount"].sum().reset_index()
daily_totals.columns = ["Date", "Spent"]
daily_burn = daily_totals["Spent"].mean() if not daily_totals.empty else 0

if not daily_totals.empty:
    fig2 = go.Figure()
    fig2.add_trace(go.Bar(
        x=daily_totals["Date"], y=daily_totals["Spent"],
        marker_color=[RED if v > daily_burn * 1.5 else (YELLOW if v > daily_burn else GREEN) for v in daily_totals["Spent"]],
    ))
    fig2.add_hline(y=daily_burn, line_dash="dash", line_color=YELLOW, annotation_text=f"Avg: ${daily_burn:.0f}/day")
    fig2.update_layout(
        plot_bgcolor=DARK_BG, paper_bgcolor=DARK_BG, font_color="#e8eaf6",
        xaxis_title="", yaxis_title="Spent ($)",
        margin=dict(l=0, r=10, t=10, b=30), height=250, showlegend=False,
    )
    fig2.update_xaxes(gridcolor="#2d3148")
    fig2.update_yaxes(gridcolor="#2d3148")
    st.plotly_chart(fig2, use_container_width=True)


# ── MONTH PROJECTION ────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>Month Projection</span>", unsafe_allow_html=True)

pnc_month = pnc_df[pnc_df["date"] >= pd.Timestamp(month_start)]
month_out = pnc_month[(pnc_month["amount"] < 0) & (~pnc_month["category"].isin(["Transfer"]))]["amount"].abs().sum()
days_elapsed = max(1, (today - month_start).days + 1)
next_mo_dt = today.replace(month=today.month + 1, day=1) if today.month < 12 else today.replace(year=today.year + 1, month=1, day=1)
days_left = (next_mo_dt - today).days
projected_spend = month_out + (daily_burn * days_left)
projected_net = (WEEKLY_NET_PAY * 4.33) - projected_spend

c1, c2, c3 = st.columns(3)
with c1:
    st.markdown(f'<div class="metric-card"><div class="metric-label">SPENT SO FAR</div><div class="metric-yellow">${month_out:,.0f}</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown(f'<div class="metric-card"><div class="metric-label">DAILY BURN</div><div class="metric-yellow">${daily_burn:,.0f}/day</div></div>', unsafe_allow_html=True)
with c3:
    net_class = "metric-green" if projected_net >= 0 else "metric-red"
    net_sign = "+" if projected_net >= 0 else "-"
    st.markdown(f'<div class="metric-card"><div class="metric-label">PROJECTED NET</div><div class="{net_class}">{net_sign}${abs(projected_net):,.0f}</div></div>', unsafe_allow_html=True)


# ── TRANSACTION EXPLORER ─────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"<span class='section-header'>Transaction Explorer</span>", unsafe_allow_html=True)

col_f1, col_f2, col_f3, col_f4 = st.columns(4)
with col_f1:
    acct_filter = st.multiselect("Account", sorted(df["account"].unique()), default=None)
with col_f2:
    cat_filter = st.multiselect("Category", sorted(df["category"].unique()), default=None)
with col_f3:
    status_filter = st.multiselect("Status", sorted(df["status"].unique()), default=None)
with col_f4:
    min_date = df["date"].min().date()
    max_date = df["date"].max().date()
    default_start = max(min_date, (today - timedelta(days=90)).date())
    date_range = st.date_input("Date Range", value=(default_start, max_date))

filtered = df.copy()
if acct_filter:
    filtered = filtered[filtered["account"].isin(acct_filter)]
if cat_filter:
    filtered = filtered[filtered["category"].isin(cat_filter)]
if status_filter:
    filtered = filtered[filtered["status"].isin(status_filter)]
if len(date_range) == 2:
    filtered = filtered[(filtered["date"].dt.date >= date_range[0]) & (filtered["date"].dt.date <= date_range[1])]

filtered = filtered.sort_values("date", ascending=False)
display_df = filtered[["date", "account", "desc", "amount", "category", "status"]].copy()
display_df["date"] = display_df["date"].dt.strftime("%m/%d/%Y")
display_df["amount"] = display_df["amount"].apply(lambda x: f"${x:,.2f}" if x >= 0 else f"-${abs(x):,.2f}")
display_df.columns = ["Date", "Account", "Description", "Amount", "Category", "Status"]

st.dataframe(display_df, use_container_width=True, height=400,
    column_config={
        "Status": st.column_config.TextColumn(width="small"),
        "Amount": st.column_config.TextColumn(width="small"),
        "Account": st.column_config.TextColumn(width="medium"),
    })
st.markdown(f'<div style="color:{MUTED};font-size:12px;margin-top:4px">Showing {len(filtered):,} of {len(df):,} transactions</div>', unsafe_allow_html=True)


# ── FOOTER ───────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f'<div style="text-align:center;color:{MUTED};font-size:12px">SAM Finance -- Powered by Rocket Money<br>Export weekly from Rocket Money for fresh data<br>60-Day Plan: April 7 - June 1, 2026</div>', unsafe_allow_html=True)
