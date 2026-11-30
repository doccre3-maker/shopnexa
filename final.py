"""
ShopNexa — Meesho-style E-commerce with SQLite
Run:  streamlit run app.py

Demo logins:
  Admin :  admin / admin123
  User  :  user  / user123
"""

import os
import sys
import inspect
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
    initial_sidebar_state="expanded",
)

# =========================================================
# PINK THEME CSS
# =========================================================
st.markdown("""
<style>
    :root {
        --pink:        #f43397;
        --pink-hover:  #d9267f;
        --pink-light:  #ffe0ec;
        --pink-bg:     #fff0f6;
        --pink-border: #f8c8da;
        --green:       #03a685;
        --text:        #2d1a24;
        --muted:       #8a5d6e;
    }

    /* ---------- GLOBAL BACKGROUND ---------- */
    .stApp {
        background: linear-gradient(180deg, #fff0f6 0%, #ffe4f0 100%);
        background-attachment: fixed;
        color: var(--text);
    }

    [data-testid="stAppViewContainer"] > .main {
        background: transparent;
    }

    /* ---------- TOP HEADER ---------- */
    [data-testid="stHeader"] {
        background: rgba(255, 240, 246, 0.85) !important;
        backdrop-filter: blur(8px);
    }

    /* ---------- SIDEBAR ---------- */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #ffe0ec 0%, #ffd0e2 100%);
        border-right: 1px solid var(--pink-border);
    }
    [data-testid="stSidebar"] * { color: var(--text); }
    [data-testid="stSidebar"] hr { border-color: var(--pink-border); }

    /* ---------- BORDERED CONTAINERS (PRODUCT CARDS) ---------- */
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: #ffffff;
        border: 1px solid var(--pink-border) !important;
        border-radius: 12px;
        box-shadow: 0 2px 10px rgba(244, 51, 151, 0.08);
        transition: box-shadow 0.2s ease;
    }
    [data-testid="stVerticalBlockBorderWrapper"]:hover {
        box-shadow: 0 4px 18px rgba(244, 51, 151, 0.16);
    }

    /* ---------- PRODUCT TEXT ---------- */
    .product-name  { font-weight: 600; color: var(--text); margin: 6px 0 4px 0;
                     font-size: 0.95rem; height: 2.4em; overflow: hidden; line-height: 1.2em; }
    .product-price { font-weight: 700; color: var(--pink); font-size: 1.05rem; }
    .product-mrp   { color: #999; text-decoration: line-through; margin-left: 6px; font-size: 0.82rem; }
    .product-disc  { color: var(--green); font-weight: 600; font-size: 0.82rem; margin-left: 4px; }

    /* ---------- HERO BANNER ---------- */
    .hero {
        background: linear-gradient(135deg, #f43397 0%, #ff7eb3 100%);
        padding: 32px; border-radius: 16px; color: white; margin-bottom: 24px;
        box-shadow: 0 8px 24px rgba(244, 51, 151, 0.28);
    }
    .hero h1 { margin: 0 0 6px 0; color: #fff; }
    .hero p  { margin: 0; opacity: 0.95; }

    .price-big { font-size: 2rem; font-weight: 800; color: var(--pink); }
    .mrp-big   { font-size: 1.1rem; color: #999; text-decoration: line-through; margin-left: 10px; }
    .disc-big  { font-size: 1.1rem; color: var(--green); font-weight: 700; margin-left: 10px; }

    /* ---------- DELIVERY BOX ---------- */
    .delivery-box {
        background: #f0fdf4; border-left: 4px solid #22c55e;
        padding: 12px 16px; border-radius: 8px; margin: 14px 0;
    }
    .delivery-box .lbl { font-size: 0.85rem; color: #666; text-transform: uppercase; letter-spacing: 0.5px; }
    .delivery-box .val { font-size: 1.15rem; color: #16a34a; font-weight: 700; margin-top: 4px; }
    .delivery-box .sub { font-size: 0.82rem; color: #666; margin-top: 3px; }

    /* ---------- BUTTONS ---------- */
    .stButton > button {
        border-radius: 8px; font-weight: 600;
        transition: all 0.2s ease;
    }
    [data-testid="baseButton-primary"] {
        background: var(--pink) !important;
        color: #ffffff !important;
        border: 1px solid var(--pink) !important;
        box-shadow: 0 2px 6px rgba(244, 51, 151, 0.25);
    }
    [data-testid="baseButton-primary"]:hover {
        background: var(--pink-hover) !important;
        border-color: var(--pink-hover) !important;
        box-shadow: 0 4px 12px rgba(244, 51, 151, 0.35);
    }
    [data-testid="baseButton-secondary"] {
        background: #ffffff !important;
        color: var(--pink) !important;
        border: 1px solid var(--pink) !important;
    }
    [data-testid="baseButton-secondary"]:hover {
        background: var(--pink) !important;
        color: #ffffff !important;
    }

    /* ---------- INPUTS / TEXTAREAS / SELECTS ---------- */
    [data-baseweb="input"],
    [data-baseweb="textarea"],
    [data-baseweb="select"] > div {
        background: #ffffff !important;
        border: 1px solid var(--pink-border) !important;
        border-radius: 8px !important;
    }
    [data-baseweb="input"]:focus-within,
    [data-baseweb="textarea"]:focus-within {
        border-color: var(--pink) !important;
        box-shadow: 0 0 0 3px rgba(244, 51, 151, 0.15) !important;
    }

    /* ---------- TABS ---------- */
    .stTabs [data-baseweb="tab-list"] {
        background: #ffe0ec; border-radius: 10px; padding: 4px; gap: 4px;
    }
    .stTabs [data-baseweb="tab"] {
        color: var(--pink); border-radius: 8px; font-weight: 600;
    }
    .stTabs [aria-selected="true"] {
        background: #ffffff !important;
        color: var(--pink) !important;
        box-shadow: 0 2px 6px rgba(244, 51, 151, 0.15);
    }

    /* ---------- EXPANDER ---------- */
    [data-testid="stExpander"] {
        background: #ffffff;
        border: 1px solid var(--pink-border) !important;
        border-radius: 10px;
        overflow: hidden;
    }
    [data-testid="stExpander"] summary { color: var(--text); font-weight: 600; }

    /* ---------- METRICS ---------- */
    [data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid var(--pink-border);
        border-radius: 10px;
        padding: 14px;
        box-shadow: 0 2px 6px rgba(244, 51, 151, 0.06);
    }
    [data-testid="stMetricValue"] { color: var(--pink) !important; }

    /* ---------- ALERTS ---------- */
    .stAlert {
        background: #fff5f9 !important;
        border: 1px solid var(--pink-border) !important;
        border-left: 4px solid var(--pink) !important;
        border-radius: 8px !important;
    }

    /* ---------- RADIO GROUP ---------- */
    [data-testid="stRadio"] > div {
        background: #ffffff;
        padding: 10px;
        border-radius: 8px;
        border: 1px solid var(--pink-border);
    }

    /* ---------- DATAFRAME ---------- */
    [data-testid="stDataFrame"] {
        background: #ffffff;
        border: 1px solid var(--pink-border);
        border-radius: 10px;
        padding: 4px;
    }

    /* ---------- CAPTIONS ---------- */
    .stCaption, [data-testid="stCaptionContainer"] {
        color: var(--muted) !important;
    }

    /* ---------- NUMBER INPUT +/- ---------- */
    [data-testid="stNumberInput"] button {
        background: #ffe0ec !important;
        color: var(--pink) !important;
        border: none !important;
    }
    [data-testid="stNumberInput"] button:hover {
        background: var(--pink) !important;
        color: #ffffff !important;
    }

    /* ---------- SELECTBOX DROPDOWN ---------- */
    [data-baseweb="popover"] ul {
        background: #ffffff;
        border: 1px solid var(--pink-border);
    }
    [data-baseweb="menu"] li[aria-selected="true"] {
        background: #ffe0ec !important;
        color: var(--pink) !important;
    }

    /* ---------- FORMS ---------- */
    [data-testid="stForm"] { border: none; padding: 0; }

    /* ---------- SCROLLBAR (nice touch) ---------- */
    ::-webkit-scrollbar { width: 10px; height: 10px; }
    ::-webkit-scrollbar-track { background: #ffe0ec; }
    ::-webkit-scrollbar-thumb {
        background: #f8a5c5; border-radius: 5px;
    }
    ::-webkit-scrollbar-thumb:hover { background: var(--pink); }
</style>
""", unsafe_allow_html=True)


# =========================================================
# LOGGING
# =========================================================
def log(msg: str):
    print(f"[ShopNexa] {msg}", file=sys.stderr)


# =========================================================
# VERSION-SAFE IMAGE HELPER
# =========================================================
def st_image(img, caption=None):
    """st.image() that works on old AND new Streamlit versions."""
    try:
        params = inspect.signature(st.image).parameters
        if "use_container_width" in params:                       # Streamlit ≥ 1.40
            return st.image(img, caption=caption, use_container_width=True)
        if "use_column_width" in params:                          # Streamlit < 1.40
            return st.image(img, caption=caption, use_column_width=True)
    except Exception:
        pass
    return st.image(img, caption=caption)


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
# IMAGE HELPER
# =========================================================
def product_image_url(p: dict) -> str:
    url = (p.get("image_url") or "").strip()
    if url:
        return url
    slug = urllib.parse.quote(p["name"].replace(" ", "-").lower()[:40])
    return f"https://picsum.photos/seed/{slug}/600/600"


# =========================================================
# AUTH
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
# PRODUCT CARD
# =========================================================
def render_product_card(p: dict, col):
    disc = int((p["mrp"] - p["price"]) / p["mrp"] * 100) if p["mrp"] else 0
    with col:
        with st.container(border=True):
            st_image(product_image_url(p))
            st.markdown(f"**{p['name']}**")
            st.markdown(
                f"<span style='color:#f43397;font-weight:700;font-size:1.05rem;'>₹{p['price']:.0f}</span> "
                f"<span style='color:#888;text-decoration:line-through;font-size:0.82rem;'>₹{p['mrp']:.0f}</span> "
                f"<span style='color:#03a685;font-weight:600;font-size:0.82rem;'>{disc}% off</span>",
                unsafe_allow_html=True,
            )
            st.caption(f"⭐ {p['rating']} · {p['category']}")
            if st.button("View", key=f"view_{p['id']}", use_container_width=True):
                nav_to(f"product_{p['id']}")


# =========================================================
# SIDEBAR
# =========================================================
def sidebar():
    st.sidebar.markdown(
        "<h2 style='color:#f43397;margin-bottom:0;'>🛍️ ShopNexa</h2>"
        "<p style='color:#8a5d6e;margin-top:0;font-size:0.85rem;'>Style. Shop. Smile.</p>",
        unsafe_allow_html=True,
    )
    auth = st.session_state.get("auth")
    if not auth:
        st.sidebar.info("👋 Please log in to start shopping.")
        st.sidebar.markdown("---")
        st.sidebar.caption("**Demo accounts**")
        st.sidebar.code("admin / admin123  (admin)\nuser  / user123   (user)", language="text")
        return

    st.sidebar.markdown(f"**👤 {auth['username']}**")
    st.sidebar.caption(f"Role: `{auth['role']}`")
    st.sidebar.markdown("---")
    page = st.session_state.page

    if auth["role"] == "user":
        cnt = cart_count(auth["user_id"])
        items = [
            ("🏠 Home",         "home"),
            (f"🛒 Cart ({cnt})", "cart"),
            ("📦 My Orders",    "orders"),
        ]
    else:
        items = [
            ("📊 Dashboard",  "admin_dash"),
            ("📦 Products",   "admin_products"),
            ("🛍️ Orders",     "admin_orders"),
            ("👥 Users",      "admin_users"),
        ]

    for label, target in items:
        if st.sidebar.button(label, use_container_width=True,
                             type="primary" if page == target else "secondary"):
            nav_to(target)

    st.sidebar.markdown("---")
    if st.sidebar.button("🚪 Logout", use_container_width=True):
        st.session_state.auth = None
        st.session_state.page = "login"
        st.rerun()


# =========================================================
# LOGIN / REGISTER
# =========================================================
def show_login_page():
    st.markdown("""
    <div class="hero">
        <h1>🛍️ Welcome to ShopNexa</h1>
        <p>Fashion · Electronics · Home · Beauty — all in one place</p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 1.4, 1])
    with col2:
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


# =========================================================
# HOME
# =========================================================
def show_home():
    auth = st.session_state.auth
    st.markdown(f"""
    <div class="hero">
        <h1>Hey {auth['username']} 👋</h1>
        <p>Grab the hottest deals across Fashion, Electronics, Home & Beauty</p>
    </div>
    """, unsafe_allow_html=True)

    cat_rows = run_query(
        "SELECT DISTINCT category FROM products WHERE category IS NOT NULL ORDER BY category",
        fetch=True,
    )
    cats = ["All"] + [r["category"] for r in cat_rows]

    fc1, fc2 = st.columns([2, 3])
    with fc1:
        selected_cat = st.selectbox("Category", cats, label_visibility="collapsed")
    with fc2:
        q = st.text_input("Search", placeholder="🔍 Search products...",
                          label_visibility="collapsed")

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
        return

    st.markdown(f"#### {len(products)} products found")
    cols = st.columns(4)
    for i, p in enumerate(products):
        render_product_card(p, cols[i % 4])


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
    disc = int((p["mrp"] - p["price"]) / p["mrp"] * 100) if p["mrp"] else 0
    earliest, latest = estimate_delivery_range()

    if st.button("← Back"):
        nav_to("home")

    col1, col2 = st.columns([1, 1])
    with col1:
        st_image(product_image_url(p))

    with col2:
        st.markdown(f"## {p['name']}")
        st.markdown(
            f"<span style='color:#f43397;font-weight:700;'>⭐ {p['rating']}</span> "
            f"· {p['category']} · <span style='color:#888;'>{p['stock']} in stock</span>",
            unsafe_allow_html=True,
        )
        st.markdown("---")
        st.markdown(
            f"<span class='price-big'>₹{p['price']:.0f}</span>"
            f"<span class='mrp-big'>₹{p['mrp']:.0f}</span>"
            f"<span class='disc-big'>{disc}% off</span>",
            unsafe_allow_html=True,
        )
        st.markdown(f"*{p['description'] or 'No description available.'}*")

        st.markdown(f"""
        <div class="delivery-box">
            <div class="lbl">🚚 Delivery Estimate</div>
            <div class="val">Get it by {latest.strftime('%a, %d %b')}</div>
            <div class="sub">3–5 working days · <strong>FREE delivery</strong>
                &nbsp;·&nbsp; Earliest: {earliest.strftime('%d %b')}</div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")
        qty = st.number_input("Quantity", min_value=1, max_value=max(1, int(p["stock"])),
                              value=1, step=1)
        a, b = st.columns(2)
        with a:
            if st.button("🛒 Add to Cart", type="primary", use_container_width=True):
                add_to_cart(st.session_state.auth["user_id"], pid, qty)
                st.success(f"Added {qty} × {p['name']} to cart")
        with b:
            if st.button("⚡ Buy Now", use_container_width=True):
                add_to_cart(st.session_state.auth["user_id"], pid, qty)
                nav_to("cart")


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
def show_cart():
    uid = st.session_state.auth["user_id"]
    items = run_query(
        """SELECT c.id AS cid, c.quantity, p.*
           FROM cart c JOIN products p ON c.product_id = p.id
           WHERE c.user_id = ? ORDER BY c.id""",
        (uid,), fetch=True,
    )

    st.markdown("## 🛒 Your Cart")
    if not items:
        st.info("Your cart is empty.")
        if st.button("🏠 Start Shopping", type="primary"):
            nav_to("home")
        return

    total = 0
    for it in items:
        subtotal = it["price"] * it["quantity"]
        total += subtotal

        c1, c2, c3, c4, c5 = st.columns([1, 3, 1.5, 1.5, 1])
        with c1:
            st_image(product_image_url(it))
        c2.markdown(f"**{it['name']}**")
        c2.caption(f"₹{it['price']:.0f} each · {it['category']}")
        new_qty = c3.number_input(
            "Qty", min_value=1, max_value=10, value=it["quantity"],
            key=f"qty_{it['cid']}", label_visibility="collapsed",
        )
        if new_qty != it["quantity"]:
            run_query("UPDATE cart SET quantity=? WHERE id=?", (new_qty, it["cid"]))
            st.rerun()
        c4.markdown(
            f"<div style='text-align:right;font-weight:700;color:#f43397;"
            f"font-size:1.05rem;padding-top:6px;'>₹{subtotal:.0f}</div>",
            unsafe_allow_html=True,
        )
        if c5.button("🗑️", key=f"del_{it['cid']}"):
            run_query("DELETE FROM cart WHERE id=?", (it["cid"],))
            st.rerun()

    st.markdown("---")
    st.markdown(f"### Order Total: **₹{total:.0f}**")
    st.caption("🚚 Free delivery · Delivery estimate shown at checkout")
    if st.button("Proceed to Checkout →", type="primary", use_container_width=True):
        nav_to("checkout")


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

    st.markdown("## 💳 Checkout")
    st.info(
        f"🚚 **Delivery in 3–5 working days** "
        f"(by {latest.strftime('%d %b %Y')}) · **FREE** shipping"
    )

    with st.form("checkout_form"):
        st.markdown("#### 📍 Delivery Address")
        r1, r2 = st.columns(2)
        name  = r1.text_input("Full Name *")
        phone = r2.text_input("Phone *")
        addr  = st.text_area("Address (House, Street, Area) *", height=80)
        r3, r4 = st.columns(2)
        city  = r3.text_input("City *")
        pin   = r4.text_input("PIN Code *")

        st.markdown("#### 💰 Payment Method")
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

        st.markdown("---")
        st.markdown(f"### Amount Payable: **₹{total:.0f}**")
        place = st.form_submit_button("Place Order ✅", type="primary",
                                      use_container_width=True)

    if place:
        if not all([name, phone, addr, city, pin]):
            st.error("Please fill in all address fields.")
        else:
            full_addr = f"{name}, {phone}\n{addr}\n{city} — {pin}"

            days = delivery_days_for_payment(pay)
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
            st.success(
                f"🎉 Order **#{oid}** placed successfully!\n\n"
                f"🚚 **Dispatch by {dispatch_dt.strftime('%d %b')}** · "
                f"**Expected delivery {delivery_dt.strftime('%d %b %Y')}**"
            )
            nav_to("orders")


# =========================================================
# MY ORDERS (user)
# =========================================================
def show_orders():
    uid = st.session_state.auth["user_id"]
    orders = run_query(
        "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC",
        (uid,), fetch=True,
    )
    st.markdown("## 📦 My Orders")
    if not orders:
        st.info("You haven't placed any orders yet.")
        if st.button("🏠 Start Shopping", type="primary"):
            nav_to("home")
        return

    for o in orders:
        items = run_query(
            "SELECT * FROM order_items WHERE order_id = ?", (o["id"],), fetch=True,
        )
        status_emoji = {
            "Pending": "⏳", "Confirmed": "✅", "Shipped": "🚚",
            "Delivered": "📦", "Cancelled": "❌",
        }.get(o["status"], "•")
        header = (
            f"{status_emoji} Order #{o['id']} · ₹{o['total']:.0f} · "
            f"{o['status']} · {o['created_at'][:16]}"
        )
        with st.expander(header, expanded=False):
            for it in items:
                st.markdown(f"- {it['quantity']} × **{it['product_name']}** — ₹{it['price']:.0f}")

            st.markdown("---")
            c1, c2 = st.columns(2)
            c1.markdown(f"**📤 Dispatch by**  \n{fmt_date(o.get('dispatch_date'))}")
            c2.markdown(f"**🚚 Expected delivery**  \n{fmt_date(o.get('delivery_date'))}")
            st.caption(f"**Delivery to:** {o['address']}")
            st.caption(f"**Payment:** {o['payment_method']}")


# =========================================================
# ADMIN — DASHBOARD
# =========================================================
def show_admin_dashboard():
    st.markdown("## 📊 Admin Dashboard")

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

    st.markdown("### Recent Orders")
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


# =========================================================
# ADMIN — PRODUCTS CRUD
# =========================================================
def show_admin_products():
    st.markdown("## 📦 Manage Products")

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
                st.success("Product added.")
                st.rerun()

    products = run_query("SELECT * FROM products ORDER BY id DESC", fetch=True)
    st.markdown(f"### All Products ({len(products)})")
    for p in products:
        label = f"**{p['name']}** — ₹{p['price']:.0f}  · stock {p['stock']}"
        with st.expander(label):
            colA, colB = st.columns([3, 1])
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
                    if st.form_submit_button("💾 Save Changes"):
                        run_query(
                            """UPDATE products
                               SET name=?, description=?, price=?, mrp=?, stock=?, rating=?, image_url=?
                               WHERE id=?""",
                            (n, d, pr, mr, stk, rt, img.strip() or None, p["id"]),
                        )
                        st.success("Saved.")
                        st.rerun()
            with colB:
                st_image(product_image_url(p))
                if st.button("🗑️ Delete", key=f"delp_{p['id']}", use_container_width=True):
                    run_query("DELETE FROM cart WHERE product_id=?", (p["id"],))
                    run_query("DELETE FROM products WHERE id=?", (p["id"],))
                    st.success("Deleted.")
                    st.rerun()


# =========================================================
# ADMIN — ORDERS
# =========================================================
def show_admin_orders():
    st.markdown("## 🛍️ Manage Orders")
    orders = run_query("""
        SELECT o.*, u.username FROM orders o
        JOIN users u ON o.user_id = u.id
        ORDER BY o.id DESC
    """, fetch=True)
    if not orders:
        st.info("No orders yet.")
        return

    statuses = ["Pending", "Confirmed", "Shipped", "Delivered", "Cancelled"]
    for o in orders:
        items = run_query(
            "SELECT * FROM order_items WHERE order_id=?", (o["id"],), fetch=True,
        )
        header = (
            f"Order #{o['id']} · {o['username']} · ₹{o['total']:.0f} · "
            f"{o['status']} · {o['created_at'][:16]}"
        )
        with st.expander(header):
            for it in items:
                st.markdown(
                    f"- {it['quantity']} × **{it['product_name']}** — ₹{it['price']:.0f}"
                )
            st.markdown("---")
            c1, c2 = st.columns(2)
            c1.markdown(f"**📤 Dispatch by**  \n{fmt_date(o.get('dispatch_date'))}")
            c2.markdown(f"**🚚 Expected delivery**  \n{fmt_date(o.get('delivery_date'))}")
            st.caption(f"**Address:** {o['address']}")
            st.caption(f"**Payment:** {o['payment_method']}")

            c1, c2 = st.columns([2, 1])
            idx = statuses.index(o["status"]) if o["status"] in statuses else 0
            new_status = c1.selectbox(
                "Update status", statuses, index=idx, key=f"st_{o['id']}",
                label_visibility="collapsed",
            )
            if c2.button("Apply", key=f"apply_{o['id']}", use_container_width=True):
                run_query("UPDATE orders SET status=? WHERE id=?", (new_status, o["id"]))
                st.success("Updated.")
                st.rerun()


# =========================================================
# ADMIN — USERS
# =========================================================
def show_admin_users():
    st.markdown("## 👥 Registered Users")
    users = run_query(
        "SELECT id, username, email, role, created_at FROM users ORDER BY id",
        fetch=True,
    )
    st.dataframe(pd.DataFrame(users), use_container_width=True, hide_index=True)

    st.markdown("### Order history by user")
    summary = run_query("""
        SELECT u.username, COUNT(o.id) AS orders, COALESCE(SUM(o.total),0) AS spend
        FROM users u LEFT JOIN orders o ON u.id = o.user_id
        WHERE u.role = 'user'
        GROUP BY u.id ORDER BY spend DESC
    """, fetch=True)
    st.dataframe(pd.DataFrame(summary), use_container_width=True, hide_index=True)


# =========================================================
# ROUTER
# =========================================================
def main():
    if "auth" not in st.session_state:
        st.session_state.auth = None
    if "page" not in st.session_state:
        st.session_state.page = "login"

    sidebar()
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