"""
ShopNexa — Meesho-style E-commerce with SQLite  (Premium UI edition)
Run:  streamlit run app.py

Demo logins:
  Admin :  admin / admin123
  User  :  user  / user123
"""

import os
import sys
import html as _html
import sqlite3
import hashlib
import urllib.parse
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

# =========================================================
# CONFIG
# =========================================================
_APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH  = os.environ.get("SHOPNEXA_DB", os.path.join(_APP_DIR, "shopnexa.db"))

st.set_page_config(
    page_title="ShopNexa — Online Store",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# =========================================================
# GLOBAL STYLES
# =========================================================
GLOBAL_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap');

:root {
    --pink: #f43397;
    --pink-2: #ff7eb3;
    --pink-soft: #ffe3f1;
    --violet: #7c5cff;
    --green: #03a685;
    --ink: #1f1b2d;
    --muted: #7b7791;
    --card: #ffffff;
    --line: #efeaf7;
    --shadow-sm: 0 2px 10px rgba(80, 40, 120, 0.06);
    --shadow-md: 0 10px 30px rgba(80, 40, 120, 0.12);
    --shadow-pink: 0 10px 28px rgba(244, 51, 151, 0.28);
}

/* ---------- base ---------- */
.stApp {
    background:
        radial-gradient(1100px 480px at 8% -8%, #ffe3f1 0%, transparent 60%),
        radial-gradient(900px 480px at 100% 0%, #e9e4ff 0%, transparent 55%),
        #fbf9ff;
    color: var(--ink);
}
.stApp, .stApp p, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp h5, .stApp button, .stApp input, .stApp textarea, .stApp li {
    font-family: 'Poppins', system-ui, -apple-system, 'Segoe UI', sans-serif;
}
header[data-testid="stHeader"], #MainMenu, footer,
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"], [data-testid="stToolbar"] { display: none !important; }

.block-container { padding-top: 0 !important; padding-bottom: 2rem; max-width: 1280px; }

/* ---------- sticky moving title bar ---------- */
.st-key-topnav {
    position: sticky; top: 0; z-index: 1000;
    background: rgba(255, 255, 255, 0.9);
    -webkit-backdrop-filter: blur(16px); backdrop-filter: blur(16px);
    border-radius: 0 0 22px 22px;
    box-shadow: 0 10px 30px rgba(120, 60, 160, 0.14);
    padding: 0 14px 12px 14px;
    margin-bottom: 18px;
    gap: 0.55rem !important;
    border-bottom: 1px solid rgba(244, 51, 151, 0.12);
    animation: navDrop 0.6s cubic-bezier(.2,.8,.2,1);
}
@keyframes navDrop { from { transform: translateY(-40px); opacity: 0; } to { transform: none; opacity: 1; } }

.ticker {
    overflow: hidden; margin: 0 -14px; border-radius: 0;
    background: linear-gradient(90deg, #f43397, #ff7eb3, #7c5cff, #f43397);
    background-size: 300% 100%;
    animation: tickerShine 10s linear infinite;
    color: #fff; font-size: 0.78rem; font-weight: 500; letter-spacing: .2px;
}
@keyframes tickerShine { from { background-position: 0% 0; } to { background-position: 300% 0; } }
.ticker-track {
    display: inline-flex; white-space: nowrap; padding: 7px 0;
    animation: tickerScroll 34s linear infinite;
}
.ticker:hover .ticker-track { animation-play-state: paused; }
.ticker-track span { padding: 0 34px; }
@keyframes tickerScroll { from { transform: translateX(0); } to { transform: translateX(-50%); } }

.brand { display: flex; align-items: center; gap: 10px; padding-top: 4px; }
.brand-logo {
    width: 42px; height: 42px; border-radius: 13px; display: grid; place-items: center;
    background: linear-gradient(135deg, #f43397, #ff7eb3); font-size: 1.35rem;
    box-shadow: var(--shadow-pink); animation: floaty 3.2s ease-in-out infinite;
}
@keyframes floaty { 0%,100% { transform: translateY(0) rotate(-4deg); } 50% { transform: translateY(-4px) rotate(4deg); } }
.brand-text {
    font-size: 1.55rem; font-weight: 800; letter-spacing: -0.5px;
    background: linear-gradient(90deg, #f43397, #7c5cff, #f43397);
    background-size: 200% auto; -webkit-background-clip: text; background-clip: text;
    -webkit-text-fill-color: transparent; color: transparent;
    animation: brandFlow 5s linear infinite;
}
@keyframes brandFlow { to { background-position: 200% center; } }
.brand-tag { display: block; font-size: 0.62rem; color: var(--muted); margin-top: -4px; letter-spacing: 1.4px; text-transform: uppercase; }

.user-chip {
    display: flex; align-items: center; justify-content: flex-end; gap: 8px;
    font-weight: 600; font-size: 0.88rem; color: var(--ink); padding-top: 6px; white-space: nowrap;
}
.user-chip small {
    background: var(--pink-soft); color: var(--pink); padding: 2px 9px; border-radius: 999px;
    font-size: 0.68rem; font-weight: 700; text-transform: uppercase; letter-spacing: .6px;
}

/* nav buttons */
.st-key-topnav .stButton > button {
    border-radius: 999px; font-weight: 600; font-size: 0.86rem; padding: 0.45rem 0.9rem;
    transition: all .22s ease; white-space: nowrap;
}
.st-key-topnav .stButton > button[kind="secondary"],
.st-key-topnav .stButton > button[data-testid="stBaseButton-secondary"] {
    background: transparent; border: 1px solid transparent; color: #4a4560;
}
.st-key-topnav .stButton > button[kind="secondary"]:hover,
.st-key-topnav .stButton > button[data-testid="stBaseButton-secondary"]:hover {
    background: var(--pink-soft); color: var(--pink); transform: translateY(-1px);
}
.st-key-topnav .stButton > button[kind="primary"],
.st-key-topnav .stButton > button[data-testid="stBaseButton-primary"] {
    background: linear-gradient(135deg, #f43397, #ff7eb3); border: none; color: #fff;
    box-shadow: var(--shadow-pink);
}

/* ---------- general buttons ---------- */
.stButton > button, .stFormSubmitButton > button {
    border-radius: 12px; font-weight: 600; transition: all .2s ease;
}
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"],
.stButton > button[data-testid="stBaseButton-primary"],
.stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"] {
    background: linear-gradient(135deg, #f43397, #ff5aa9); border: none; color: #fff;
    box-shadow: 0 6px 18px rgba(244, 51, 151, 0.28);
}
.stButton > button[kind="primary"]:hover, .stFormSubmitButton > button[kind="primary"]:hover,
.stButton > button[data-testid="stBaseButton-primary"]:hover,
.stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"]:hover {
    transform: translateY(-2px); box-shadow: 0 10px 24px rgba(244, 51, 151, 0.38); color: #fff;
}
.stButton > button[kind="secondary"]:hover,
.stButton > button[data-testid="stBaseButton-secondary"]:hover {
    border-color: var(--pink); color: var(--pink);
}

/* ---------- inputs ---------- */
.stTextInput input, .stTextArea textarea, .stNumberInput input {
    border-radius: 12px !important;
}
.stTextInput > div > div, .stNumberInput > div > div, .stTextArea > div > div, .stSelectbox > div > div {
    border-radius: 12px !important;
}
.stTextInput > div > div:focus-within, .stTextArea > div > div:focus-within {
    box-shadow: 0 0 0 3px rgba(244, 51, 151, 0.18) !important; border-color: var(--pink) !important;
}
[data-testid="stForm"] { border: none; padding: 0; }

/* ---------- hero ---------- */
.hero {
    position: relative; overflow: hidden; color: #fff; border-radius: 26px;
    padding: 40px 42px; margin-bottom: 22px;
    background: linear-gradient(120deg, #f43397, #ff7eb3 45%, #7c5cff);
    background-size: 220% 220%; animation: heroShift 12s ease infinite;
    box-shadow: 0 18px 44px rgba(244, 51, 151, 0.28);
}
@keyframes heroShift { 0%,100% { background-position: 0% 50%; } 50% { background-position: 100% 50%; } }
.hero::before, .hero::after {
    content: ""; position: absolute; border-radius: 50%; background: rgba(255,255,255,0.14);
    animation: blob 9s ease-in-out infinite;
}
.hero::before { width: 260px; height: 260px; right: -60px; top: -80px; }
.hero::after  { width: 180px; height: 180px; right: 160px; bottom: -90px; animation-delay: -4s; }
@keyframes blob { 0%,100% { transform: translate(0,0) scale(1); } 50% { transform: translate(-20px, 14px) scale(1.12); } }
.hero h1 { margin: 0 0 8px 0; font-size: 2.3rem; font-weight: 800; letter-spacing: -0.8px; position: relative; z-index: 1; color: #fff; }
.hero p  { margin: 0; opacity: 0.95; font-size: 1.02rem; position: relative; z-index: 1; color: #fff; }
.hero-chips { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 20px; position: relative; z-index: 1; }
.hero-chip {
    background: rgba(255,255,255,0.2); border: 1px solid rgba(255,255,255,0.35);
    -webkit-backdrop-filter: blur(6px); backdrop-filter: blur(6px);
    padding: 7px 16px; border-radius: 999px; font-size: 0.82rem; font-weight: 600;
}

/* ---------- perks strip ---------- */
.perks { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 22px; }
.perk {
    background: var(--card); border: 1px solid var(--line); border-radius: 16px; padding: 14px 16px;
    display: flex; gap: 12px; align-items: center; box-shadow: var(--shadow-sm); transition: all .25s ease;
}
.perk:hover { transform: translateY(-3px); box-shadow: var(--shadow-md); }
.perk .ic { font-size: 1.5rem; width: 44px; height: 44px; display: grid; place-items: center; border-radius: 12px; background: var(--pink-soft); }
.perk b { display: block; font-size: 0.88rem; color: var(--ink); }
.perk span { font-size: 0.75rem; color: var(--muted); }
@media (max-width: 900px) { .perks { grid-template-columns: repeat(2, 1fr); } }

/* ---------- page header ---------- */
.page-head { margin: 4px 0 16px 0; }
.page-head h2 { margin: 0; font-size: 1.7rem; font-weight: 800; letter-spacing: -0.5px; color: var(--ink); padding: 0; }
.page-head p  { margin: 2px 0 0 0; color: var(--muted); font-size: 0.9rem; }
.section-title { font-weight: 700; font-size: 1.1rem; margin: 18px 0 10px; color: var(--ink); }

/* ---------- category pills ---------- */
.st-key-catpills div[role="radiogroup"] { gap: 8px; flex-wrap: wrap; }
.st-key-catpills div[role="radiogroup"] label {
    background: #fff; border: 1px solid var(--line); padding: 6px 16px; border-radius: 999px;
    cursor: pointer; transition: all .2s ease; box-shadow: var(--shadow-sm);
}
.st-key-catpills div[role="radiogroup"] label > div:first-child { display: none; }
.st-key-catpills div[role="radiogroup"] label:hover { border-color: var(--pink); transform: translateY(-1px); }
.st-key-catpills div[role="radiogroup"] label:has(input:checked) {
    background: linear-gradient(135deg, #f43397, #ff7eb3); border-color: transparent; box-shadow: var(--shadow-pink);
}
.st-key-catpills div[role="radiogroup"] label:has(input:checked) p { color: #fff !important; font-weight: 700; }
.st-key-catpills div[role="radiogroup"] label p { font-size: 0.86rem; font-weight: 500; margin: 0; }

/* ---------- product cards ---------- */
[class*="st-key-card_"] {
    background: var(--card); border: 1px solid var(--line) !important; border-radius: 20px !important;
    padding: 10px 10px 12px 10px !important; box-shadow: var(--shadow-sm);
    transition: transform .28s cubic-bezier(.2,.8,.2,1), box-shadow .28s ease, border-color .28s ease;
    animation: cardIn .5s ease both;
}
[class*="st-key-card_"]:hover { transform: translateY(-6px); box-shadow: var(--shadow-md); border-color: rgba(244, 51, 151, 0.35) !important; }
@keyframes cardIn { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; transform: none; } }

.pc-img { position: relative; border-radius: 14px; overflow: hidden; aspect-ratio: 1 / 1; background: #f3eefb; }
.pc-img img { width: 100%; height: 100%; object-fit: cover; display: block; transition: transform .5s ease; }
[class*="st-key-card_"]:hover .pc-img img { transform: scale(1.08); }
.pc-badge {
    position: absolute; left: 10px; top: 10px; background: var(--green); color: #fff;
    font-size: 0.7rem; font-weight: 700; padding: 3px 10px; border-radius: 999px; box-shadow: 0 4px 10px rgba(3,166,133,.35);
}
.pc-rating {
    position: absolute; right: 10px; bottom: 10px; background: rgba(255,255,255,0.95); color: var(--ink);
    font-size: 0.72rem; font-weight: 700; padding: 3px 9px; border-radius: 999px; box-shadow: var(--shadow-sm);
}
.pc-low {
    position: absolute; left: 10px; bottom: 10px; background: #fff1f1; color: #e11d48;
    font-size: 0.68rem; font-weight: 700; padding: 3px 9px; border-radius: 999px;
}
.pc-name { font-weight: 600; font-size: 0.95rem; color: var(--ink); margin: 10px 2px 0; line-height: 1.25; min-height: 2.4em;
           display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.pc-cat  { font-size: 0.74rem; color: var(--muted); margin: 2px 2px 4px; text-transform: uppercase; letter-spacing: .8px; }
.pc-prices { margin: 2px 2px 8px; }
.pc-price { font-weight: 800; color: var(--pink); font-size: 1.15rem; }
.pc-mrp   { color: #a29eb5; text-decoration: line-through; margin-left: 7px; font-size: 0.82rem; }
.pc-off   { color: var(--green); font-weight: 700; font-size: 0.8rem; margin-left: 6px; }

/* ---------- detail page ---------- */
.detail-img { border-radius: 24px; overflow: hidden; box-shadow: var(--shadow-md); background: #fff; border: 1px solid var(--line); }
.detail-img img { width: 100%; display: block; aspect-ratio: 1 / 1; object-fit: cover; }
.price-big { font-size: 2.3rem; font-weight: 800; color: var(--pink); letter-spacing: -1px; }
.mrp-big   { font-size: 1.1rem; color: #a29eb5; text-decoration: line-through; margin-left: 12px; }
.disc-big  { font-size: 0.95rem; color: #fff; background: var(--green); font-weight: 700; margin-left: 12px; padding: 3px 12px; border-radius: 999px; }
.meta-row  { color: var(--muted); font-size: 0.9rem; margin: 4px 0 10px; }
.meta-row b { color: var(--pink); }
.perk-row  { display: flex; gap: 10px; flex-wrap: wrap; margin: 10px 0 4px; }
.perk-pill { background: #fff; border: 1px solid var(--line); padding: 6px 14px; border-radius: 999px; font-size: 0.78rem; font-weight: 600; color: #4a4560; box-shadow: var(--shadow-sm); }

.delivery-box {
    background: linear-gradient(135deg, #f0fdf6, #e7fbef); border: 1px solid #c8f1d8; border-left: 5px solid #22c55e;
    padding: 14px 18px; border-radius: 14px; margin: 14px 0;
}
.delivery-box .lbl { font-size: 0.75rem; color: #5b6b62; text-transform: uppercase; letter-spacing: 1px; font-weight: 600; }
.delivery-box .val { font-size: 1.2rem; color: #15803d; font-weight: 800; margin-top: 4px; }
.delivery-box .sub { font-size: 0.82rem; color: #5b6b62; margin-top: 3px; }

/* ---------- cart / summary ---------- */
[class*="st-key-cartrow_"] {
    background: var(--card); border: 1px solid var(--line) !important; border-radius: 18px !important;
    padding: 8px 12px !important; box-shadow: var(--shadow-sm); transition: box-shadow .25s ease;
}
[class*="st-key-cartrow_"]:hover { box-shadow: var(--shadow-md); }
.thumb { width: 78px; height: 78px; object-fit: cover; border-radius: 14px; display: block; }
.ci-name  { font-weight: 600; font-size: 0.98rem; color: var(--ink); }
.ci-meta  { font-size: 0.78rem; color: var(--muted); margin-top: 2px; }
.ci-price { text-align: right; font-weight: 800; color: var(--pink); font-size: 1.1rem; }

.summary {
    background: var(--card); border: 1px solid var(--line); border-radius: 20px; padding: 20px 22px;
    box-shadow: var(--shadow-md);
}
.summary h4 { margin: 0 0 12px; font-size: 1.05rem; font-weight: 700; padding: 0; }
.sum-row { display: flex; justify-content: space-between; padding: 6px 0; font-size: 0.92rem; color: #4a4560; }
.sum-row.save { color: var(--green); font-weight: 600; }
.sum-row.total { border-top: 1px dashed #e2dcef; margin-top: 8px; padding-top: 12px; font-size: 1.15rem; font-weight: 800; color: var(--ink); }
.sum-row.total span:last-child { color: var(--pink); }
.sum-item { display: flex; justify-content: space-between; font-size: 0.85rem; padding: 4px 0; color: #4a4560; }

.steps { display: flex; gap: 8px; align-items: center; margin-bottom: 16px; flex-wrap: wrap; }
.stp { padding: 6px 16px; border-radius: 999px; font-size: 0.8rem; font-weight: 600; background: #fff; border: 1px solid var(--line); color: var(--muted); }
.stp.on { background: linear-gradient(135deg, #f43397, #ff7eb3); color: #fff; border-color: transparent; box-shadow: var(--shadow-pink); }
.stp-sep { color: #cfc8e0; }

/* ---------- orders ---------- */
.badge { display: inline-block; padding: 3px 12px; border-radius: 999px; font-size: 0.74rem; font-weight: 700; letter-spacing: .3px; }
.b-Pending   { background: #fff4db; color: #b45309; }
.b-Confirmed { background: #e0ecff; color: #1d4ed8; }
.b-Shipped   { background: #ece4ff; color: #6d28d9; }
.b-Delivered { background: #dcfce7; color: #15803d; }
.b-Cancelled { background: #fee2e2; color: #b91c1c; }

.tracker { display: flex; margin: 12px 0 6px; }
.tstep { flex: 1; text-align: center; position: relative; font-size: 0.76rem; color: var(--muted); font-weight: 600; }
.tstep::before { content: ""; position: absolute; top: 13px; left: -50%; width: 100%; height: 3px; background: #e7e1f3; z-index: 0; }
.tstep:first-child::before { display: none; }
.tstep .dot {
    width: 28px; height: 28px; border-radius: 50%; background: #e7e1f3; color: #fff; display: grid; place-items: center;
    margin: 0 auto 6px; position: relative; z-index: 1; font-size: 0.8rem; transition: all .3s ease;
}
.tstep.done .dot { background: var(--green); }
.tstep.done::before { background: var(--green); }
.tstep.now .dot { background: var(--pink); box-shadow: 0 0 0 6px rgba(244,51,151,.18); animation: pulse 1.8s infinite; }
.tstep.now::before { background: var(--green); }
.tstep.done, .tstep.now { color: var(--ink); }
@keyframes pulse { 0%,100% { box-shadow: 0 0 0 4px rgba(244,51,151,.18); } 50% { box-shadow: 0 0 0 9px rgba(244,51,151,.06); } }

.info-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 10px 0; }
.info-box { background: #faf7ff; border: 1px solid var(--line); border-radius: 12px; padding: 10px 14px; }
.info-box .k { font-size: 0.72rem; color: var(--muted); text-transform: uppercase; letter-spacing: .8px; font-weight: 600; }
.info-box .v { font-size: 0.98rem; font-weight: 700; color: var(--ink); margin-top: 2px; }

div[data-testid="stExpander"] {
    border-radius: 16px !important; border: 1px solid var(--line) !important; background: #fff;
    box-shadow: var(--shadow-sm); overflow: hidden;
}

/* ---------- admin ---------- */
[data-testid="stMetric"] {
    background: var(--card); border: 1px solid var(--line); border-radius: 18px; padding: 16px 18px;
    box-shadow: var(--shadow-sm); transition: all .25s ease; position: relative; overflow: hidden;
}
[data-testid="stMetric"]::before {
    content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 5px;
    background: linear-gradient(180deg, #f43397, #7c5cff);
}
[data-testid="stMetric"]:hover { transform: translateY(-4px); box-shadow: var(--shadow-md); }
[data-testid="stMetricValue"] { font-weight: 800; color: var(--ink); }
[data-testid="stMetricLabel"] p { color: var(--muted); font-weight: 600; }

[data-testid="stDataFrame"] { border-radius: 14px; overflow: hidden; border: 1px solid var(--line); }

/* ---------- tabs ---------- */
.stTabs [data-baseweb="tab-list"] { gap: 6px; }
.stTabs [data-baseweb="tab"] { border-radius: 999px; padding: 8px 18px; font-weight: 600; }
.stTabs [aria-selected="true"] { background: var(--pink-soft); color: var(--pink); }

/* ---------- login ---------- */
.st-key-loginbox {
    background: var(--card); border: 1px solid var(--line); border-radius: 22px; padding: 18px 22px;
    box-shadow: var(--shadow-md);
}

/* ---------- footer ---------- */
.footer {
    margin-top: 40px; padding: 22px; text-align: center; color: var(--muted); font-size: 0.82rem;
    border-top: 1px solid var(--line);
}
.footer b { color: var(--pink); }

::-webkit-scrollbar { width: 10px; }
::-webkit-scrollbar-thumb { background: #e0d6f2; border-radius: 10px; }
::-webkit-scrollbar-thumb:hover { background: var(--pink-2); }
</style>
"""
st.markdown(GLOBAL_CSS, unsafe_allow_html=True)


# =========================================================
# LOGGING
# =========================================================
def log(msg: str):
    print(f"[ShopNexa] {msg}", file=sys.stderr)


# =========================================================
# UI HELPERS (version-safe)
# =========================================================
def md_html(s: str):
    """Render raw HTML safely (strips indentation so Markdown never treats it as code)."""
    cleaned = "\n".join(line.strip() for line in s.strip().splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


def keyed_container(key: str, **kwargs):
    """st.container(key=...) on new Streamlit; plain container on old versions."""
    try:
        return st.container(key=key, **kwargs)
    except TypeError:
        kwargs.pop("key", None)
        return st.container(**kwargs)


def cols_center(spec):
    try:
        return st.columns(spec, vertical_alignment="center")
    except TypeError:
        return st.columns(spec)


def esc(x) -> str:
    return _html.escape(str(x if x is not None else ""), quote=True)


def page_header(title: str, subtitle: str = ""):
    md_html(f'<div class="page-head"><h2>{title}</h2><p>{subtitle}</p></div>')


def footer():
    md_html(
        '<div class="footer">Made with 💗 by <b>ShopNexa</b> · Style. Shop. Smile. · '
        'Free delivery on every order</div>'
    )


def toast(msg: str, icon: str = "✅"):
    try:
        st.toast(msg, icon=icon)
    except Exception:
        st.success(msg)


# =========================================================
# DATE / DELIVERY HELPERS
# =========================================================
def add_business_days(start: datetime, n: int) -> datetime:
    current = start
    added = 0
    while added < n:
        current += timedelta(days=1)
        if current.weekday() < 5:
            added += 1
    return current


def estimate_delivery_range():
    today = datetime.now()
    return add_business_days(today, 3), add_business_days(today, 5)


def delivery_days_for_payment(payment_method: str) -> int:
    return 5 if payment_method == "Cash on Delivery" else 3


def fmt_date(iso_or_str) -> str:
    if not iso_or_str:
        return "—"
    s = str(iso_or_str)[:10]
    try:
        return datetime.fromisoformat(s).strftime("%d %b %Y")
    except ValueError:
        return s


# =========================================================
# DATABASE
# =========================================================
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def run_query(query, params=(), fetch=False):
    conn = get_conn()
    try:
        c = conn.cursor()
        c.execute(query, params)
        if fetch:
            return [dict(r) for r in c.fetchall()]
        conn.commit()
        return c.lastrowid
    finally:
        conn.close()


def hash_password(pw: str, salt: str = "shopnexa_static_salt_v1") -> str:
    return hashlib.sha256((salt + pw).encode()).hexdigest()


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    email TEXT,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT,
    category TEXT,
    price REAL NOT NULL,
    mrp REAL NOT NULL,
    emoji TEXT DEFAULT '🛒',
    color TEXT DEFAULT '#ffe0ec',
    image_url TEXT,
    stock INTEGER DEFAULT 100,
    rating REAL DEFAULT 4.0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS cart (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER DEFAULT 1,
    added_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    total REAL NOT NULL,
    address TEXT,
    payment_method TEXT,
    status TEXT DEFAULT 'Pending',
    dispatch_date TEXT,
    delivery_date TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    product_name TEXT,
    quantity INTEGER NOT NULL,
    price REAL NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(id)
);
"""

USERS_TABLE_DDL = """
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    email TEXT,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
"""

SEED_PRODUCTS = [
    ("Cotton Kurta Set", "Soft daily-wear cotton kurta set, perfect for any occasion", "Fashion",
     599, 1499, "👗", "#ffe0ec",
     "https://images.unsplash.com/photo-1610030469983-98e550d6193c?w=600&auto=format&fit=crop", 60, 4.4),
    ("Men's Casual Shirt", "Slim-fit printed casual shirt for men", "Fashion",
     449, 999, "👔", "#dce9ff",
     "https://images.unsplash.com/photo-1602810318383-e386cc2a3ccf?w=600&auto=format&fit=crop", 80, 4.1),
    ("Sports Sneakers", "Lightweight running shoes with cushioned sole", "Fashion",
     899, 1999, "👟", "#e6f4ea",
     "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=600&auto=format&fit=crop", 45, 4.5),
    ("Ladies Handbag", "Trendy PU-leather shoulder bag with zip", "Fashion",
     699, 1499, "👜", "#fff0dc",
     "https://images.unsplash.com/photo-1584917865442-de89df76afd3?w=600&auto=format&fit=crop", 35, 4.2),
    ("Wireless Earbuds", "Bluetooth 5.3, 30-hr battery, touch controls", "Electronics",
     1299, 2999, "🎧", "#e0e8ff",
     "https://images.unsplash.com/photo-1590658268037-6bf12165a8df?w=600&auto=format&fit=crop", 90, 4.6),
    ("Smart Watch", "Fitness tracking, heart rate, AMOLED display", "Electronics",
     1999, 4999, "⌚", "#f0e0ff",
     "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=600&auto=format&fit=crop", 55, 4.4),
    ("Bluetooth Speaker", "Portable 10W speaker with deep bass", "Electronics",
     999, 1999, "🔊", "#e0f4f4",
     "https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?w=600&auto=format&fit=crop", 70, 4.3),
    ("Bedsheet Set", "King-size cotton bedsheet with 2 pillow covers", "Home",
     399, 999, "🛏️", "#fff5e0",
     "https://images.unsplash.com/photo-1522771739844-6a9f6d5f14af?w=600&auto=format&fit=crop", 100, 4.0),
    ("Cushion Cover Pack", "Set of 5 premium velvet cushion covers", "Home",
     299, 699, "🛋️", "#ffe6e6",
     "https://images.unsplash.com/photo-1584100936595-c0654b55a2e2?w=600&auto=format&fit=crop", 120, 3.9),
    ("Kitchen Organizer", "Multi-slot kitchen storage rack, easy install", "Home",
     499, 999, "🍽️", "#e6ffe6",
     "https://images.unsplash.com/photo-1556909114-f6e7ad7d3136?w=600&auto=format&fit=crop", 65, 4.2),
    ("Face Care Combo", "Face wash + scrub + moisturizer combo", "Beauty",
     349, 799, "💄", "#ffe0f0",
     "https://images.unsplash.com/photo-1556228720-195a672e8a03?w=600&auto=format&fit=crop", 150, 4.5),
    ("Luxury Perfume", "Long-lasting floral fragrance, 100ml", "Beauty",
     599, 1299, "🌸", "#fff0f5",
     "https://images.unsplash.com/photo-1541643600914-78b084683601?w=600&auto=format&fit=crop", 80, 4.3),
]


# ---------------- schema introspection ----------------
def _table_exists(table: str) -> bool:
    conn = get_conn()
    try:
        c = conn.cursor()
        c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,))
        return c.fetchone() is not None
    finally:
        conn.close()


def _table_columns(table: str) -> dict:
    conn = get_conn()
    try:
        c = conn.cursor()
        c.execute(f"PRAGMA table_info({table})")
        return {
            row[1]: {"type": row[2], "notnull": bool(row[3]),
                     "default": row[4], "pk": row[5]}
            for row in c.fetchall()
        }
    finally:
        conn.close()


# ---------------- migrations ----------------
def migrate_stale_users_schema():
    if not _table_exists("users"):
        return
    cols = _table_columns("users")
    expected = {"id", "username", "email", "password_hash", "role", "created_at"}
    actual = set(cols.keys())
    missing_required = {"username", "password_hash"} - actual
    extra_required = [n for n, info in cols.items()
                      if n not in expected and info["notnull"] and info["default"] is None]
    if not missing_required and not extra_required:
        return
    log("users schema mismatch — rebuilding table")

    preserve = []
    select_cols = [c for c in ("id", "username", "email", "password_hash", "role", "created_at")
                   if c in actual]
    if "username" in actual and "password_hash" in actual:
        conn = get_conn()
        try:
            c = conn.cursor()
            c.execute(f"SELECT {', '.join(select_cols)} FROM users")
            preserve = [tuple(r) for r in c.fetchall()]
        finally:
            conn.close()

    conn = get_conn()
    try:
        c = conn.cursor()
        c.execute("DROP TABLE users")
        c.execute(USERS_TABLE_DDL)
        for row in preserve:
            d = dict(zip(select_cols, row))
            try:
                c.execute(
                    "INSERT INTO users (id, username, email, password_hash, role, created_at) "
                    "VALUES (?,?,?,?,?,?)",
                    (d.get("id"), d.get("username"), d.get("email"),
                     d.get("password_hash"), d.get("role", "user"), d.get("created_at")),
                )
            except sqlite3.IntegrityError as e:
                log(f"Could not preserve user row: {e}")
        conn.commit()
    finally:
        conn.close()


def migrate_add_product_image_column():
    if not _table_exists("products"):
        return
    if "image_url" not in _table_columns("products"):
        conn = get_conn()
        try:
            conn.execute("ALTER TABLE products ADD COLUMN image_url TEXT")
            conn.commit()
            log("Migrated: added products.image_url")
        finally:
            conn.close()


def migrate_add_order_dates():
    if not _table_exists("orders"):
        return
    cols = _table_columns("orders")
    conn = get_conn()
    try:
        if "dispatch_date" not in cols:
            conn.execute("ALTER TABLE orders ADD COLUMN dispatch_date TEXT")
            log("Migrated: added orders.dispatch_date")
        if "delivery_date" not in cols:
            conn.execute("ALTER TABLE orders ADD COLUMN delivery_date TEXT")
            log("Migrated: added orders.delivery_date")
        conn.commit()
    finally:
        conn.close()


def backfill_seed_images():
    for row in SEED_PRODUCTS:
        name, img_url = row[0], row[7]
        run_query(
            "UPDATE products SET image_url = ? "
            "WHERE name = ? AND (image_url IS NULL OR TRIM(image_url) = '')",
            (img_url, name),
        )


def ensure_demo_account(username: str, email: str, password: str, role: str):
    ph = hash_password(password)
    conn = get_conn()
    try:
        c = conn.cursor()
        c.execute("SELECT id, password_hash, role FROM users WHERE username = ?", (username,))
        row = c.fetchone()
        if row is None:
            c.execute(
                "INSERT INTO users (username, email, password_hash, role) VALUES (?,?,?,?)",
                (username, email, ph, role),
            )
            log(f"Seeded demo account: {username} / {role}")
        elif row["password_hash"] != ph or row["role"] != role:
            c.execute(
                "UPDATE users SET password_hash = ?, role = ?, email = COALESCE(email, ?) "
                "WHERE id = ?",
                (ph, role, email, row["id"]),
            )
            log(f"Repaired demo account: {username} / {role}")
        else:
            log(f"Demo account OK: {username}")
        conn.commit()
    finally:
        conn.close()


def init_db():
    log(f"DB path: {DB_PATH}")
    conn = get_conn()
    try:
        conn.executescript(SCHEMA)
    finally:
        conn.close()

    migrate_stale_users_schema()
    migrate_add_product_image_column()
    migrate_add_order_dates()

    ensure_demo_account("admin", "admin@shopnexa.com", "admin123", "admin")
    ensure_demo_account("user",  "user@shopnexa.com",  "user123",  "user")

    conn = get_conn()
    try:
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM products")
        if c.fetchone()[0] == 0:
            c.executemany(
                """INSERT INTO products
                   (name, description, category, price, mrp, emoji, color, image_url, stock, rating)
                   VALUES (?,?,?,?,?,?,?,?,?,?)""",
                SEED_PRODUCTS,
            )
            conn.commit()
            log(f"Seeded {len(SEED_PRODUCTS)} products")
        else:
            log("Products already present")
    finally:
        conn.close()

    backfill_seed_images()
    log("init_db complete")


def reset_demo_db():
    try:
        if os.path.exists(DB_PATH):
            os.remove(DB_PATH)
            log(f"Deleted DB at {DB_PATH}")
    except PermissionError:
        st.error(f"Close any other process using `{DB_PATH}` and try again.")
        return False
    init_db()
    return True


# =========================================================
# IMAGE HELPERS
# =========================================================
def fallback_image_url(p: dict) -> str:
    slug = urllib.parse.quote(p["name"].replace(" ", "-").lower()[:40])
    return f"https://picsum.photos/seed/{slug}/600/600"


def product_image_url(p: dict) -> str:
    url = (p.get("image_url") or "").strip()
    return url if url else fallback_image_url(p)


def img_tag(p: dict, css_class: str = "") -> str:
    url = esc(product_image_url(p))
    fb = esc(fallback_image_url(p))
    alt = esc(p.get("name", "product"))
    return (
        f'<img class="{css_class}" src="{url}" alt="{alt}" loading="lazy" '
        f"onerror=\"this.onerror=null;this.src='{fb}';\"/>"
    )


# =========================================================
# AUTH / SHARED DATA
# =========================================================
def try_login(username: str, password: str):
    rows = run_query(
        "SELECT id, username, role, password_hash FROM users WHERE username = ?",
        (username,), fetch=True,
    )
    if not rows:
        log(f"Login failed: no such user '{username}'")
        return None
    u = rows[0]
    if u["password_hash"] != hash_password(password):
        log(f"Login failed: hash mismatch for '{username}'")
        return None
    log(f"Login OK: '{username}' ({u['role']})")
    return {"user_id": u["id"], "username": u["username"], "role": u["role"]}


def cart_count(user_id: int) -> int:
    rows = run_query(
        "SELECT COALESCE(SUM(quantity),0) AS n FROM cart WHERE user_id = ?",
        (user_id,), fetch=True,
    )
    return int(rows[0]["n"]) if rows else 0


def nav_to(page: str):
    st.session_state.page = page
    st.rerun()


# =========================================================
# TOP (MOVING) TITLE BAR
# =========================================================
TICKER_ITEMS = [
    "🔥 Mega Sale — up to 70% OFF on Fashion, Electronics, Home & Beauty",
    "🚚 FREE delivery on every order",
    "⚡ Prepaid orders delivered in just 3 working days",
    "💳 UPI · Cards · Net Banking · Cash on Delivery",
    "🔄 Easy 7-day returns",
    "🎁 New arrivals added every week",
    "⭐ Loved by thousands of happy shoppers",
]


def _ticker_html() -> str:
    spans = "".join(f"<span>{t}</span>" for t in TICKER_ITEMS)
    # duplicated so the -50% translate loops seamlessly
    return f'<div class="ticker"><div class="ticker-track">{spans}{spans}</div></div>'


def _brand_html() -> str:
    return (
        '<div class="brand"><div class="brand-logo">🛍️</div>'
        '<div><span class="brand-text">ShopNexa</span>'
        '<span class="brand-tag">Style · Shop · Smile</span></div></div>'
    )


def top_nav():
    auth = st.session_state.get("auth")
    page = st.session_state.page

    with keyed_container("topnav"):
        md_html(_ticker_html())

        if not auth:
            c1, c2 = cols_center([3, 2])
            with c1:
                md_html(_brand_html())
            with c2:
                md_html('<div class="user-chip">👋 Welcome, guest</div>')
            return

        if auth["role"] == "user":
            cnt = cart_count(auth["user_id"])
            items = [
                ("🏠 Home", "home"),
                (f"🛒 Cart ({cnt})", "cart"),
                ("📦 My Orders", "orders"),
            ]
        else:
            items = [
                ("📊 Dashboard", "admin_dash"),
                ("📦 Products", "admin_products"),
                ("🛍️ Orders", "admin_orders"),
                ("👥 Users", "admin_users"),
            ]

        def is_active(target: str) -> bool:
            if page == target:
                return True
            if target == "home" and page.startswith("product_"):
                return True
            if target == "cart" and page == "checkout":
                return True
            return False

        widths = [2.4] + [1.45] * len(items) + [max(0.2, 6.0 - 1.45 * len(items)), 1.7, 1.1]
        cols = cols_center(widths)

        with cols[0]:
            md_html(_brand_html())
        for i, (label, target) in enumerate(items, start=1):
            with cols[i]:
                if st.button(label, key=f"nav_{target}", use_container_width=True,
                             type="primary" if is_active(target) else "secondary"):
                    nav_to(target)
        with cols[-2]:
            md_html(
                f'<div class="user-chip">👤 {esc(auth["username"])}'
                f'<small>{esc(auth["role"])}</small></div>'
            )
        with cols[-1]:
            if st.button("🚪 Logout", key="nav_logout", use_container_width=True):
                st.session_state.auth = None
                st.session_state.page = "login"
                st.rerun()


# =========================================================
# PRODUCT CARD
# =========================================================
def render_product_card(p: dict, col):
    disc = int((p["mrp"] - p["price"]) / p["mrp"] * 100) if p["mrp"] else 0
    low = ""
    if 0 < int(p["stock"]) <= 10:
        low = f'<span class="pc-low">Only {int(p["stock"])} left</span>'
    elif int(p["stock"]) <= 0:
        low = '<span class="pc-low">Out of stock</span>'
    with col:
        with keyed_container(f"card_{p['id']}", border=True):
            md_html(f"""
            <div class="pc-img">
                {img_tag(p)}
                <span class="pc-badge">{disc}% OFF</span>
                {low}
                <span class="pc-rating">⭐ {p['rating']}</span>
            </div>
            <div class="pc-name">{esc(p['name'])}</div>
            <div class="pc-cat">{esc(p['category'])}</div>
            <div class="pc-prices">
                <span class="pc-price">₹{p['price']:.0f}</span>
                <span class="pc-mrp">₹{p['mrp']:.0f}</span>
            </div>
            """)
            if st.button("View Details", key=f"view_{p['id']}", use_container_width=True):
                nav_to(f"product_{p['id']}")


# =========================================================
# LOGIN / REGISTER
# =========================================================
def show_login_page():
    md_html("""
    <div class="hero">
        <h1>Welcome to ShopNexa 🛍️</h1>
        <p>Fashion · Electronics · Home · Beauty — all in one place, at prices you'll love.</p>
        <div class="hero-chips">
            <span class="hero-chip">🚚 Free delivery</span>
            <span class="hero-chip">⚡ 3-day prepaid shipping</span>
            <span class="hero-chip">🔄 7-day returns</span>
            <span class="hero-chip">🔒 Secure checkout</span>
        </div>
    </div>
    """)

    col1, col2, col3 = st.columns([1, 1.5, 1])
    with col2:
        with keyed_container("loginbox"):
            tab_login, tab_register = st.tabs(["🔐 Login", "📝 Create Account"])

            with tab_login:
                with st.form("login_form"):
                    u = st.text_input("Username", placeholder="Enter your username")
                    p = st.text_input("Password", type="password", placeholder="Enter your password")
                    submit = st.form_submit_button("Login", type="primary", use_container_width=True)
                if submit:
                    if not u or not p:
                        st.error("Please enter both username and password.")
                    else:
                        auth = try_login(u.strip(), p)
                        if auth:
                            st.session_state.auth = auth
                            st.session_state.page = (
                                "admin_dash" if auth["role"] == "admin" else "home"
                            )
                            st.rerun()
                        else:
                            st.error("❌ Invalid username or password.")

                st.info("**Demo:** `admin / admin123` · `user / user123`")

                with st.expander("🛠️ Developer tools"):
                    st.caption(f"DB: `{DB_PATH}`")
                    if st.button("🔧 Reset demo database", use_container_width=True):
                        if reset_demo_db():
                            st.success("Database reset. Try logging in again.")
                            st.rerun()

            with tab_register:
                with st.form("register_form"):
                    nu   = st.text_input("Username", key="reg_u", placeholder="Pick a username")
                    ne   = st.text_input("Email (optional)", key="reg_e")
                    npw  = st.text_input("Password", type="password", key="reg_p")
                    npw2 = st.text_input("Confirm password", type="password", key="reg_p2")
                    reg = st.form_submit_button("Create Account", type="primary",
                                                use_container_width=True)
                if reg:
                    if not nu or not npw:
                        st.error("Username and password are required.")
                    elif npw != npw2:
                        st.error("Passwords don't match.")
                    elif len(npw) < 4:
                        st.error("Password must be at least 4 characters.")
                    else:
                        try:
                            new_id = run_query(
                                "INSERT INTO users (username, email, password_hash, role) VALUES (?,?,?,?)",
                                (nu.strip(), ne, hash_password(npw), "user"),
                            )
                            st.session_state.auth = {"user_id": new_id, "username": nu.strip(), "role": "user"}
                            st.session_state.page = "home"
                            st.success(f"Welcome, {nu}! 🎉")
                            st.rerun()
                        except sqlite3.IntegrityError:
                            st.error("That username is already taken.")
    footer()


# =========================================================
# HOME
# =========================================================
def show_home():
    auth = st.session_state.auth
    prod_total = run_query("SELECT COUNT(*) n FROM products", fetch=True)[0]["n"]
    cat_total = run_query(
        "SELECT COUNT(DISTINCT category) n FROM products WHERE category IS NOT NULL", fetch=True
    )[0]["n"]

    md_html(f"""
    <div class="hero">
        <h1>Hey {esc(auth['username'])} 👋</h1>
        <p>Grab the hottest deals across Fashion, Electronics, Home &amp; Beauty</p>
        <div class="hero-chips">
            <span class="hero-chip">🛍️ {prod_total} products</span>
            <span class="hero-chip">🗂️ {cat_total} categories</span>
            <span class="hero-chip">🚚 Free delivery</span>
            <span class="hero-chip">💸 Up to 70% OFF</span>
        </div>
    </div>
    <div class="perks">
        <div class="perk"><div class="ic">🚚</div><div><b>Free Delivery</b><span>On every order</span></div></div>
        <div class="perk"><div class="ic">⚡</div><div><b>Fast Shipping</b><span>3 days for prepaid</span></div></div>
        <div class="perk"><div class="ic">🔄</div><div><b>Easy Returns</b><span>7-day hassle-free</span></div></div>
        <div class="perk"><div class="ic">🔒</div><div><b>Secure Payments</b><span>UPI · Card · COD</span></div></div>
    </div>
    """)

    cat_rows = run_query(
        "SELECT DISTINCT category FROM products WHERE category IS NOT NULL ORDER BY category",
        fetch=True,
    )
    cats = ["All"] + [r["category"] for r in cat_rows]

    q = st.text_input("Search", placeholder="🔍 Search for products, brands and more...",
                      label_visibility="collapsed")
    with keyed_container("catpills"):
        selected_cat = st.radio("Category", cats, horizontal=True, label_visibility="collapsed")

    where, params = [], []
    if selected_cat != "All":
        where.append("category = ?")
        params.append(selected_cat)
    if q.strip():
        where.append("(name LIKE ? OR description LIKE ?)")
        params.extend([f"%{q.strip()}%"] * 2)
    sql = "SELECT * FROM products" + (" WHERE " + " AND ".join(where) if where else "")
    sql += " ORDER BY id DESC"
    products = run_query(sql, tuple(params), fetch=True)

    if not products:
        st.warning("No products found. Try a different search or category.")
        footer()
        return

    md_html(f'<div class="section-title">✨ {len(products)} products found</div>')
    cols = st.columns(4)
    for i, p in enumerate(products):
        render_product_card(p, cols[i % 4])
    footer()


# =========================================================
# PRODUCT DETAIL
# =========================================================
def show_product(pid: int):
    rows = run_query("SELECT * FROM products WHERE id = ?", (pid,), fetch=True)
    if not rows:
        st.error("Product not found.")
        if st.button("← Back to Home"):
            nav_to("home")
        return
    p = rows[0]
    auth = st.session_state.auth
    disc = int((p["mrp"] - p["price"]) / p["mrp"] * 100) if p["mrp"] else 0
    earliest, latest = estimate_delivery_range()

    if st.button("← Back"):
        nav_to("home" if auth["role"] == "user" else "admin_products")

    col1, col2 = st.columns([1, 1], gap="large")
    with col1:
        md_html(f'<div class="detail-img">{img_tag(p)}</div>')

    with col2:
        md_html(f"""
        <h2 style="margin:0;font-weight:800;letter-spacing:-0.5px;">{esc(p['name'])}</h2>
        <div class="meta-row"><b>⭐ {p['rating']}</b> · {esc(p['category'])} · {p['stock']} in stock</div>
        <div style="margin:8px 0;">
            <span class="price-big">₹{p['price']:.0f}</span>
            <span class="mrp-big">₹{p['mrp']:.0f}</span>
            <span class="disc-big">{disc}% off</span>
        </div>
        <div style="color:#5d5875;font-size:0.95rem;line-height:1.6;margin-top:10px;">
            {esc(p['description'] or 'No description available.')}
        </div>
        <div class="perk-row">
            <span class="perk-pill">🔄 7-day returns</span>
            <span class="perk-pill">🔒 Secure payment</span>
            <span class="perk-pill">✅ 100% genuine</span>
        </div>
        <div class="delivery-box">
            <div class="lbl">🚚 Delivery Estimate</div>
            <div class="val">Get it by {latest.strftime('%a, %d %b')}</div>
            <div class="sub">3–5 working days · <strong>FREE delivery</strong>
                &nbsp;·&nbsp; Earliest: {earliest.strftime('%d %b')}</div>
        </div>
        """)

        if auth["role"] != "user":
            st.info("👑 You're viewing as admin — log in with a user account to purchase.")
        elif int(p["stock"]) <= 0:
            st.error("This product is currently out of stock.")
        else:
            qty = st.number_input("Quantity", min_value=1, max_value=max(1, int(p["stock"])),
                                  value=1, step=1)
            a, b = st.columns(2)
            with a:
                if st.button("🛒 Add to Cart", type="primary", use_container_width=True):
                    add_to_cart(auth["user_id"], pid, qty)
                    toast(f"Added {qty} × {p['name']} to cart", "🛒")
            with b:
                if st.button("⚡ Buy Now", use_container_width=True):
                    add_to_cart(auth["user_id"], pid, qty)
                    nav_to("cart")
    footer()


def add_to_cart(user_id: int, product_id: int, qty: int):
    existing = run_query(
        "SELECT id, quantity FROM cart WHERE user_id = ? AND product_id = ?",
        (user_id, product_id), fetch=True,
    )
    if existing:
        run_query(
            "UPDATE cart SET quantity = ? WHERE id = ?",
            (existing[0]["quantity"] + qty, existing[0]["id"]),
        )
    else:
        run_query(
            "INSERT INTO cart (user_id, product_id, quantity) VALUES (?,?,?)",
            (user_id, product_id, qty),
        )


# =========================================================
# CART
# =========================================================
def checkout_steps(active: int):
    labels = ["🛒 Cart", "💳 Checkout", "📦 Done"]
    parts = []
    for i, lab in enumerate(labels):
        parts.append(f'<span class="stp {"on" if i == active else ""}">{lab}</span>')
        if i < len(labels) - 1:
            parts.append('<span class="stp-sep">›</span>')
    md_html(f'<div class="steps">{"".join(parts)}</div>')


def show_cart():
    uid = st.session_state.auth["user_id"]
    items = run_query(
        """SELECT c.id AS cid, c.quantity, p.*
           FROM cart c JOIN products p ON c.product_id = p.id
           WHERE c.user_id = ? ORDER BY c.id""",
        (uid,), fetch=True,
    )

    page_header("🛒 Your Cart", "Review your items before checkout")
    if not items:
        st.info("Your cart is empty. Let's fix that!")
        if st.button("🏠 Start Shopping", type="primary"):
            nav_to("home")
        footer()
        return

    checkout_steps(0)
    left, right = st.columns([2.1, 1], gap="large")

    total = 0
    mrp_total = 0
    with left:
        for it in items:
            subtotal = it["price"] * it["quantity"]
            total += subtotal
            mrp_total += it["mrp"] * it["quantity"]

            with keyed_container(f"cartrow_{it['cid']}", border=True):
                c1, c2, c3, c4, c5 = cols_center([1, 3, 1.4, 1.3, 0.7])
                with c1:
                    md_html(img_tag(it, "thumb"))
                with c2:
                    md_html(
                        f'<div class="ci-name">{esc(it["name"])}</div>'
                        f'<div class="ci-meta">₹{it["price"]:.0f} each · {esc(it["category"])}</div>'
                    )
                with c3:
                    new_qty = st.number_input(
                        "Qty", min_value=1, max_value=max(10, int(it["quantity"])),
                        value=int(it["quantity"]),
                        key=f"qty_{it['cid']}", label_visibility="collapsed",
                    )
                    if new_qty != it["quantity"]:
                        run_query("UPDATE cart SET quantity=? WHERE id=?", (new_qty, it["cid"]))
                        st.rerun()
                with c4:
                    md_html(f'<div class="ci-price">₹{subtotal:.0f}</div>')
                with c5:
                    if st.button("🗑️", key=f"del_{it['cid']}"):
                        run_query("DELETE FROM cart WHERE id=?", (it["cid"],))
                        st.rerun()

    savings = max(mrp_total - total, 0)
    with right:
        md_html(f"""
        <div class="summary">
            <h4>🧾 Order Summary</h4>
            <div class="sum-row"><span>Items ({sum(i['quantity'] for i in items)})</span><span>₹{mrp_total:.0f}</span></div>
            <div class="sum-row save"><span>Discount</span><span>− ₹{savings:.0f}</span></div>
            <div class="sum-row"><span>Delivery</span><span style="color:#03a685;font-weight:700;">FREE</span></div>
            <div class="sum-row total"><span>Total</span><span>₹{total:.0f}</span></div>
            <div style="margin-top:10px;font-size:0.78rem;color:#7b7791;">
                🎉 You're saving ₹{savings:.0f} on this order
            </div>
        </div>
        """)
        st.write("")
        if st.button("Proceed to Checkout →", type="primary", use_container_width=True):
            nav_to("checkout")
        if st.button("← Continue Shopping", use_container_width=True):
            nav_to("home")
    footer()


# =========================================================
# CHECKOUT
# =========================================================
def show_checkout():
    uid = st.session_state.auth["user_id"]
    items = run_query(
        """SELECT c.quantity, p.* FROM cart c
           JOIN products p ON c.product_id = p.id
           WHERE c.user_id = ?""",
        (uid,), fetch=True,
    )
    if not items:
        st.warning("Your cart is empty.")
        if st.button("← Back to Cart"):
            nav_to("cart")
        return

    total = sum(it["price"] * it["quantity"] for it in items)
    earliest, latest = estimate_delivery_range()

    page_header("💳 Checkout", "Almost there — just a few details")
    checkout_steps(1)

    left, right = st.columns([1.6, 1], gap="large")

    with left:
        md_html('<div class="section-title">💰 Payment Method</div>')
        pay = st.radio(
            "Choose",
            ["Cash on Delivery", "UPI", "Credit / Debit Card", "Net Banking"],
            horizontal=True, label_visibility="collapsed",
        )
        hint = (
            "COD orders take 5 working days"
            if pay == "Cash on Delivery"
            else "Prepaid orders arrive in 3 working days 🚀"
        )
        st.caption(f"ℹ️ {hint}")

        with st.form("checkout_form"):
            st.markdown("#### 📍 Delivery Address")
            r1, r2 = st.columns(2)
            name  = r1.text_input("Full Name *")
            phone = r2.text_input("Phone *")
            addr  = st.text_area("Address (House, Street, Area) *", height=80)
            r3, r4 = st.columns(2)
            city  = r3.text_input("City *")
            pin   = r4.text_input("PIN Code *")
            place = st.form_submit_button(f"Place Order  ·  ₹{total:.0f}  ✅", type="primary",
                                          use_container_width=True)

    days = delivery_days_for_payment(pay)
    est_delivery = add_business_days(datetime.now(), days)
    with right:
        rows_html = "".join(
            f'<div class="sum-item"><span>{it["quantity"]} × {esc(it["name"])}</span>'
            f'<span>₹{it["price"] * it["quantity"]:.0f}</span></div>'
            for it in items
        )
        md_html(f"""
        <div class="summary">
            <h4>🧾 Order Summary</h4>
            {rows_html}
            <div class="sum-row"><span>Delivery</span><span style="color:#03a685;font-weight:700;">FREE</span></div>
            <div class="sum-row total"><span>Amount Payable</span><span>₹{total:.0f}</span></div>
        </div>
        <div class="delivery-box">
            <div class="lbl">🚚 Expected Delivery</div>
            <div class="val">{est_delivery.strftime('%a, %d %b %Y')}</div>
            <div class="sub">{days} working days · {esc(pay)}</div>
        </div>
        """)

    if place:
        if not all([name, phone, addr, city, pin]):
            st.error("Please fill in all address fields.")
        else:
            full_addr = f"{name}, {phone}\n{addr}\n{city} — {pin}"

            now = datetime.now()
            dispatch_dt = add_business_days(now, 1)
            delivery_dt = add_business_days(now, days)
            dispatch_str = dispatch_dt.strftime("%Y-%m-%d")
            delivery_str = delivery_dt.strftime("%Y-%m-%d")

            oid = run_query(
                "INSERT INTO orders "
                "(user_id, total, address, payment_method, status, dispatch_date, delivery_date) "
                "VALUES (?,?,?,?,?,?,?)",
                (uid, total, full_addr, pay, "Pending", dispatch_str, delivery_str),
            )
            for it in items:
                run_query(
                    "INSERT INTO order_items (order_id, product_id, product_name, quantity, price) "
                    "VALUES (?,?,?,?,?)",
                    (oid, it["id"], it["name"], it["quantity"], it["price"]),
                )
                run_query(
                    "UPDATE products SET stock = MAX(stock - ?, 0) WHERE id = ?",
                    (it["quantity"], it["id"]),
                )
            run_query("DELETE FROM cart WHERE user_id = ?", (uid,))
            log(f"Order #{oid} placed (₹{total:.0f}, delivery {delivery_str})")
            toast(f"Order #{oid} placed successfully!", "🎉")
            nav_to("orders")
    footer()


# =========================================================
# ORDER WIDGETS
# =========================================================
STATUS_EMOJI = {
    "Pending": "⏳", "Confirmed": "✅", "Shipped": "🚚",
    "Delivered": "📦", "Cancelled": "❌",
}


def status_badge(status: str) -> str:
    return f'<span class="badge b-{esc(status)}">{STATUS_EMOJI.get(status, "•")} {esc(status)}</span>'


def order_tracker(status: str):
    if status == "Cancelled":
        md_html('<div style="margin:8px 0;">' + status_badge(status) +
                ' <span style="color:#7b7791;font-size:0.85rem;">This order was cancelled.</span></div>')
        return
    steps = ["Pending", "Confirmed", "Shipped", "Delivered"]
    idx = steps.index(status) if status in steps else 0
    parts = []
    for i, s in enumerate(steps):
        if i < idx or (i == idx and status == "Delivered"):
            cls, dot = "done", "✓"
        elif i == idx:
            cls, dot = "now", str(i + 1)
        else:
            cls, dot = "", str(i + 1)
        parts.append(f'<div class="tstep {cls}"><div class="dot">{dot}</div>{s}</div>')
    md_html(f'<div class="tracker">{"".join(parts)}</div>')


# =========================================================
# MY ORDERS (user)
# =========================================================
def show_orders():
    uid = st.session_state.auth["user_id"]
    orders = run_query(
        "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC",
        (uid,), fetch=True,
    )
    page_header("📦 My Orders", "Track your purchases in real time")
    if not orders:
        st.info("You haven't placed any orders yet.")
        if st.button("🏠 Start Shopping", type="primary"):
            nav_to("home")
        footer()
        return

    for o in orders:
        items = run_query(
            "SELECT * FROM order_items WHERE order_id = ?", (o["id"],), fetch=True,
        )
        header = (
            f"{STATUS_EMOJI.get(o['status'], '•')} Order #{o['id']} · ₹{o['total']:.0f} · "
            f"{o['status']} · {o['created_at'][:16]}"
        )
        with st.expander(header, expanded=False):
            order_tracker(o["status"])
            for it in items:
                st.markdown(f"- {it['quantity']} × **{it['product_name']}** — ₹{it['price']:.0f}")

            md_html(f"""
            <div class="info-grid">
                <div class="info-box"><div class="k">📤 Dispatch by</div><div class="v">{fmt_date(o.get('dispatch_date'))}</div></div>
                <div class="info-box"><div class="k">🚚 Expected delivery</div><div class="v">{fmt_date(o.get('delivery_date'))}</div></div>
            </div>
            """)
            st.caption(f"**Delivery to:** {o['address']}")
            st.caption(f"**Payment:** {o['payment_method']}")
    footer()


# =========================================================
# ADMIN — DASHBOARD
# =========================================================
def show_admin_dashboard():
    page_header("📊 Admin Dashboard", "Store performance at a glance")

    users_n   = run_query("SELECT COUNT(*) n FROM users WHERE role='user'", fetch=True)[0]["n"]
    prod_n    = run_query("SELECT COUNT(*) n FROM products", fetch=True)[0]["n"]
    order_n   = run_query("SELECT COUNT(*) n FROM orders", fetch=True)[0]["n"]
    revenue   = run_query("SELECT COALESCE(SUM(total),0) s FROM orders", fetch=True)[0]["s"]
    pending_n = run_query("SELECT COUNT(*) n FROM orders WHERE status='Pending'", fetch=True)[0]["n"]

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("👥 Users", users_n)
    c2.metric("📦 Products", prod_n)
    c3.metric("🛒 Orders", order_n)
    c4.metric("⏳ Pending", pending_n)
    c5.metric("💰 Revenue", f"₹{revenue:,.0f}")

    g1, g2 = st.columns(2, gap="large")
    with g1:
        md_html('<div class="section-title">📈 Orders by status</div>')
        by_status = run_query(
            "SELECT status, COUNT(*) AS orders FROM orders GROUP BY status", fetch=True
        )
        if by_status:
            st.bar_chart(pd.DataFrame(by_status).set_index("status"))
        else:
            st.info("No orders yet.")
    with g2:
        md_html('<div class="section-title">🏆 Top selling products</div>')
        top = run_query(
            "SELECT product_name, SUM(quantity) AS units FROM order_items "
            "GROUP BY product_name ORDER BY units DESC LIMIT 5", fetch=True
        )
        if top:
            st.bar_chart(pd.DataFrame(top).set_index("product_name"))
        else:
            st.info("No sales yet.")

    md_html('<div class="section-title">🕒 Recent Orders</div>')
    recent = run_query("""
        SELECT o.id, u.username, o.total, o.status, o.payment_method,
               o.delivery_date, o.created_at
        FROM orders o JOIN users u ON o.user_id = u.id
        ORDER BY o.id DESC LIMIT 15
    """, fetch=True)
    if recent:
        df = pd.DataFrame(recent)
        if "delivery_date" in df.columns:
            df["delivery_date"] = df["delivery_date"].apply(fmt_date)
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No orders yet.")
    footer()


# =========================================================
# ADMIN — PRODUCTS CRUD
# =========================================================
def show_admin_products():
    page_header("📦 Manage Products", "Add, edit and remove catalogue items")

    with st.expander("➕ Add New Product", expanded=False):
        with st.form("add_product_form"):
            c1, c2 = st.columns(2)
            name = c1.text_input("Name *")
            cat  = c2.selectbox("Category", ["Fashion", "Electronics", "Home", "Beauty", "Other"])
            c1, c2, c3 = st.columns(3)
            price = c1.number_input("Price (₹) *", min_value=0.0, value=0.0, step=10.0)
            mrp   = c2.number_input("MRP (₹) *",   min_value=0.0, value=0.0, step=10.0)
            stock = c3.number_input("Stock", min_value=0, value=100, step=1)
            desc  = st.text_area("Description", height=70)
            img_url = st.text_input(
                "Image URL (optional)",
                placeholder="https://images.unsplash.com/...  (leave empty for auto image)",
            )
            c1, c2, c3 = st.columns(3)
            emoji  = c1.text_input("Fallback emoji", "🛒")
            color  = c2.color_picker("Card color", "#ffe0ec")
            rating = c3.slider("Rating", 0.0, 5.0, 4.0, 0.1)
            ok = st.form_submit_button("Add Product", type="primary")
        if ok:
            if not name or mrp <= 0 or price <= 0 or price > mrp:
                st.error("Please provide a name, and ensure 0 < price ≤ MRP.")
            else:
                run_query(
                    """INSERT INTO products
                       (name, description, category, price, mrp, emoji, color, image_url, stock, rating)
                       VALUES (?,?,?,?,?,?,?,?,?,?)""",
                    (name, desc, cat, price, mrp, emoji, color, img_url.strip() or None,
                     stock, rating),
                )
                toast("Product added.", "✅")
                st.rerun()

    products = run_query("SELECT * FROM products ORDER BY id DESC", fetch=True)
    md_html(f'<div class="section-title">All Products ({len(products)})</div>')
    for p in products:
        label = f"{p['name']} — ₹{p['price']:.0f}  · stock {p['stock']}"
        with st.expander(label):
            colA, colB = st.columns([3, 1], gap="large")
            with colA:
                with st.form(f"edit_{p['id']}"):
                    n = st.text_input("Name", p["name"], key=f"n_{p['id']}")
                    d = st.text_area("Description", p["description"] or "", height=60,
                                     key=f"d_{p['id']}")
                    img = st.text_input("Image URL",
                                        value=p.get("image_url") or "",
                                        key=f"img_{p['id']}",
                                        placeholder="https://...")
                    cc1, cc2, cc3, cc4 = st.columns(4)
                    pr  = cc1.number_input("Price", 0.0, 1_000_000.0, float(p["price"]),
                                           key=f"pr_{p['id']}")
                    mr  = cc2.number_input("MRP", 0.0, 1_000_000.0, float(p["mrp"]),
                                           key=f"mr_{p['id']}")
                    stk = cc3.number_input("Stock", 0, 1_000_000, int(p["stock"]),
                                           key=f"st_{p['id']}")
                    rt  = cc4.number_input("Rating", 0.0, 5.0, float(p["rating"]),
                                           key=f"rt_{p['id']}")
                    if st.form_submit_button("💾 Save Changes", type="primary"):
                        run_query(
                            """UPDATE products
                               SET name=?, description=?, price=?, mrp=?, stock=?, rating=?, image_url=?
                               WHERE id=?""",
                            (n, d, pr, mr, stk, rt, img.strip() or None, p["id"]),
                        )
                        toast("Saved.", "💾")
                        st.rerun()
            with colB:
                md_html(f'<div class="detail-img">{img_tag(p)}</div>')
                st.write("")
                if st.button("🗑️ Delete", key=f"delp_{p['id']}", use_container_width=True):
                    run_query("DELETE FROM cart WHERE product_id=?", (p["id"],))
                    run_query("DELETE FROM products WHERE id=?", (p["id"],))
                    toast("Deleted.", "🗑️")
                    st.rerun()
    footer()


# =========================================================
# ADMIN — ORDERS
# =========================================================
def show_admin_orders():
    page_header("🛍️ Manage Orders", "Update statuses and track fulfilment")
    orders = run_query("""
        SELECT o.*, u.username FROM orders o
        JOIN users u ON o.user_id = u.id
        ORDER BY o.id DESC
    """, fetch=True)
    if not orders:
        st.info("No orders yet.")
        footer()
        return

    statuses = ["Pending", "Confirmed", "Shipped", "Delivered", "Cancelled"]
    for o in orders:
        items = run_query(
            "SELECT * FROM order_items WHERE order_id=?", (o["id"],), fetch=True,
        )
        header = (
            f"{STATUS_EMOJI.get(o['status'], '•')} Order #{o['id']} · {o['username']} · "
            f"₹{o['total']:.0f} · {o['status']} · {o['created_at'][:16]}"
        )
        with st.expander(header):
            order_tracker(o["status"])
            for it in items:
                st.markdown(
                    f"- {it['quantity']} × **{it['product_name']}** — ₹{it['price']:.0f}"
                )
            md_html(f"""
            <div class="info-grid">
                <div class="info-box"><div class="k">📤 Dispatch by</div><div class="v">{fmt_date(o.get('dispatch_date'))}</div></div>
                <div class="info-box"><div class="k">🚚 Expected delivery</div><div class="v">{fmt_date(o.get('delivery_date'))}</div></div>
            </div>
            """)
            st.caption(f"**Address:** {o['address']}")
            st.caption(f"**Payment:** {o['payment_method']}")

            c1, c2 = st.columns([2, 1])
            idx = statuses.index(o["status"]) if o["status"] in statuses else 0
            new_status = c1.selectbox(
                "Update status", statuses, index=idx, key=f"st_{o['id']}",
                label_visibility="collapsed",
            )
            if c2.button("Apply", key=f"apply_{o['id']}", type="primary",
                         use_container_width=True):
                run_query("UPDATE orders SET status=? WHERE id=?", (new_status, o["id"]))
                toast("Order status updated.", "✅")
                st.rerun()
    footer()


# =========================================================
# ADMIN — USERS
# =========================================================
def show_admin_users():
    page_header("👥 Registered Users", "Everyone shopping on ShopNexa")
    users = run_query(
        "SELECT id, username, email, role, created_at FROM users ORDER BY id",
        fetch=True,
    )
    st.dataframe(pd.DataFrame(users), use_container_width=True, hide_index=True)

    md_html('<div class="section-title">🧾 Order history by user</div>')
    summary = run_query("""
        SELECT u.username, COUNT(o.id) AS orders, COALESCE(SUM(o.total),0) AS spend
        FROM users u LEFT JOIN orders o ON u.id = o.user_id
        WHERE u.role = 'user'
        GROUP BY u.id ORDER BY spend DESC
    """, fetch=True)
    st.dataframe(pd.DataFrame(summary), use_container_width=True, hide_index=True)
    footer()


# =========================================================
# ROUTER
# =========================================================
def main():
    if "auth" not in st.session_state:
        st.session_state.auth = None
    if "page" not in st.session_state:
        st.session_state.page = "login"

    top_nav()
    auth = st.session_state.auth
    page = st.session_state.page

    if not auth:
        show_login_page()
        return

    if page == "home":
        show_home()
    elif page == "cart":
        show_cart()
    elif page == "checkout":
        show_checkout()
    elif page == "orders":
        show_orders()
    elif page.startswith("product_"):
        try:
            pid = int(page.split("_", 1)[1])
            show_product(pid)
        except (ValueError, IndexError):
            nav_to("home")
    elif page.startswith("admin_"):
        if auth["role"] != "admin":
            st.error("🚫 Admin access required.")
            if st.button("← Back to Home"):
                nav_to("home")
        elif page == "admin_dash":
            show_admin_dashboard()
        elif page == "admin_products":
            show_admin_products()
        elif page == "admin_orders":
            show_admin_orders()
        elif page == "admin_users":
            show_admin_users()
        else:
            nav_to("admin_dash")
    else:
        nav_to("admin_dash" if auth["role"] == "admin" else "home")


# =========================================================
# ENTRY POINT
# =========================================================
init_db()
main()
