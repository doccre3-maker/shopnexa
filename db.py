"""
ShopNexa - SQLite database layer
Handles users (user/admin roles), authentication, and cart persistence.
"""

import sqlite3
import hashlib
import secrets
from pathlib import Path
from datetime import datetime

DB_PATH = Path(r"C:\Users\user\Desktop\shopnexa\shopnexa.db")
ADMIN_REGISTRATION_CODE = "SHOPNEXA2025"   # change to your own secret


# ---------------------------------------------------------
# CONNECTION
# ---------------------------------------------------------
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create tables if missing, seed a default admin."""
    with get_conn() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT UNIQUE NOT NULL,
            email         TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt          TEXT NOT NULL,
            role          TEXT NOT NULL CHECK(role IN ('user','admin')),
            created_at    TEXT NOT NULL
        )
        """)
        conn.execute("""
        CREATE TABLE IF NOT EXISTS carts (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity   INTEGER NOT NULL DEFAULT 1,
            added_at   TEXT NOT NULL,
            UNIQUE(user_id, product_id),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )""")
        conn.commit()

        # Seed default admin if none exists
        cur = conn.execute("SELECT id FROM users WHERE role='admin' LIMIT 1")
        if not cur.fetchone():
            _create_user(conn, "admin", "admin@shopnexa.com", "admin123", "admin")


# ---------------------------------------------------------
# PASSWORD HELPERS
# ---------------------------------------------------------
def _hash(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()


def _create_user(conn, username, email, password, role):
    salt = secrets.token_hex(16)
    pw_hash = _hash(password, salt)
    conn.execute(
        "INSERT INTO users (username, email, password_hash, salt, role, created_at)"
        " VALUES (?,?,?,?,?,?)",
        (username, email, pw_hash, salt, role, datetime.now().isoformat()),
    )
    conn.commit()
    return conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]


# ---------------------------------------------------------
# AUTH & USER OPS
# ---------------------------------------------------------
def register_user(username, email, password, role="user", admin_code=None):
    username = username.strip()
    email = email.strip().lower()

    if len(username) < 3:
        return False, "Username must be at least 3 characters."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."
    if "@" not in email or "." not in email:
        return False, "Enter a valid email address."
    if role not in ("user", "admin"):
        return False, "Invalid role."
    if role == "admin" and admin_code != ADMIN_REGISTRATION_CODE:
        return False, "Invalid admin registration code."

    with get_conn() as conn:
        try:
            _create_user(conn, username, email, password, role)
            return True, f"Registration successful. You can now log in."
        except sqlite3.IntegrityError as e:
            msg = str(e).lower()
            if "username" in msg:
                return False, "Username already taken."
            if "email" in msg:
                return False, "Email already registered."
            return False, str(e)


def authenticate(username, password):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        if not row:
            return None
        if _hash(password, row["salt"]) == row["password_hash"]:
            return {k: row[k] for k in row.keys()}
        return None


def get_user_by_id(uid):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
        return {k: row[k] for k in row.keys()} if row else None


def list_users():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, username, email, role, created_at FROM users ORDER BY id"
        ).fetchall()
        return [dict(r) for r in rows]


def update_user(uid, username=None, email=None, password=None, role=None):
    with get_conn() as conn:
        try:
            if username:
                conn.execute("UPDATE users SET username=? WHERE id=?", (username.strip(), uid))
            if email:
                conn.execute("UPDATE users SET email=? WHERE id=?", (email.strip().lower(), uid))
            if role:
                conn.execute("UPDATE users SET role=? WHERE id=?", (role, uid))
            if password:
                salt = secrets.token_hex(16)
                conn.execute(
                    "UPDATE users SET password_hash=?, salt=? WHERE id=?",
                    (_hash(password, salt), salt, uid),
                )
            conn.commit()
            return True, "Updated successfully."
        except sqlite3.IntegrityError as e:
            return False, str(e)


def delete_user(uid):
    with get_conn() as conn:
        conn.execute("DELETE FROM users WHERE id=?", (uid,))
        conn.commit()


# ---------------------------------------------------------
# CART OPS
# ---------------------------------------------------------
def add_to_cart(user_id, product_id, qty=1):
    with get_conn() as conn:
        conn.execute("""
        INSERT INTO carts (user_id, product_id, quantity, added_at) VALUES (?,?,?,?)
        ON CONFLICT(user_id, product_id)
        DO UPDATE SET quantity = quantity + excluded.quantity
        """, (user_id, product_id, qty, datetime.now().isoformat()))
        conn.commit()


def decrement_cart(user_id, product_id):
    with get_conn() as conn:
        conn.execute(
            "UPDATE carts SET quantity = quantity - 1 WHERE user_id=? AND product_id=?",
            (user_id, product_id),
        )
        conn.execute(
            "DELETE FROM carts WHERE user_id=? AND product_id=? AND quantity <= 0",
            (user_id, product_id),
        )
        conn.commit()


def remove_from_cart(user_id, product_id):
    with get_conn() as conn:
        conn.execute("DELETE FROM carts WHERE user_id=? AND product_id=?",
                     (user_id, product_id))
        conn.commit()


def clear_cart(user_id):
    with get_conn() as conn:
        conn.execute("DELETE FROM carts WHERE user_id=?", (user_id,))
        conn.commit()


def get_cart(user_id):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT product_id, quantity FROM carts WHERE user_id=? ORDER BY added_at",
            (user_id,),
        ).fetchall()
        return {r["product_id"]: r["quantity"] for r in rows}


def get_all_carts():
    with get_conn() as conn:
        rows = conn.execute("""
        SELECT c.user_id, u.username, c.product_id, c.quantity, c.added_at
        FROM carts c JOIN users u ON c.user_id = u.id
        ORDER BY u.id, c.added_at
        """).fetchall()
        return [dict(r) for r in rows]


def cart_summary_all_users():
    with get_conn() as conn:
        rows = conn.execute("""
        SELECT u.id AS user_id, u.username,
               COALESCE(SUM(c.quantity), 0) AS total_items,
               COUNT(DISTINCT c.product_id) AS distinct_products
        FROM users u LEFT JOIN carts c ON u.id = c.user_id
        WHERE u.role = 'user'
        GROUP BY u.id
        ORDER BY total_items DESC, u.username
        """).fetchall()
        return [dict(r) for r in rows]


if __name__ == "__main__":
    init_db()
    print(f"[OK] Database ready at: {DB_PATH}")