import os
import sqlite3
from pathlib import Path

from werkzeug.security import generate_password_hash

if os.environ.get("VERCEL"):
    DB_PATH = Path("/tmp/smartcity.db")
else:
    DB_PATH = Path(__file__).resolve().parent / "smartcity.db"


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


SCHEMA = """
CREATE TABLE IF NOT EXISTS admins (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    father_name TEXT NOT NULL,
    cnic TEXT NOT NULL,
    phone TEXT NOT NULL,
    email TEXT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    account_status TEXT NOT NULL DEFAULT 'active'
);

CREATE TABLE IF NOT EXISTS properties (
    id INTEGER PRIMARY KEY,
    property_number TEXT NOT NULL UNIQUE,
    property_type TEXT NOT NULL,
    block TEXT NOT NULL,
    location TEXT NOT NULL,
    size TEXT NOT NULL,
    price INTEGER NOT NULL,
    sale_status TEXT NOT NULL DEFAULT 'Available',
    owner_id INTEGER REFERENCES members(id)
);

CREATE TABLE IF NOT EXISTS payment_plans (
    id INTEGER PRIMARY KEY,
    member_id INTEGER NOT NULL REFERENCES members(id),
    property_id INTEGER NOT NULL REFERENCES properties(id),
    payment_type TEXT NOT NULL,
    advance_paid INTEGER NOT NULL,
    installment_amount INTEGER NOT NULL DEFAULT 0,
    remaining_amount INTEGER NOT NULL,
    duration_years INTEGER NOT NULL DEFAULT 0,
    agreement_status TEXT NOT NULL DEFAULT 'Active',
    is_current INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS transfers (
    id INTEGER PRIMARY KEY,
    property_id INTEGER NOT NULL REFERENCES properties(id),
    previous_owner_id INTEGER REFERENCES members(id),
    new_owner_id INTEGER NOT NULL REFERENCES members(id),
    transfer_date TEXT NOT NULL,
    notes TEXT,
    transfer_status TEXT NOT NULL DEFAULT 'Completed'
);
"""


def init_db():
    conn = connect()
    conn.executescript(SCHEMA)
    if conn.execute("SELECT id FROM admins LIMIT 1").fetchone() is None:
        conn.execute(
            "INSERT INTO admins (name, username, password_hash) VALUES (?, ?, ?)",
            ("Colony Administrator", "admin", generate_password_hash("admin123")),
        )
    if conn.execute("SELECT COUNT(*) AS c FROM properties").fetchone()["c"] == 0:
        _seed(conn)
    conn.commit()
    conn.close()


def _seed(conn):
    sizes = [("5 Marla", 3500000), ("10 Marla", 6500000), ("1 Kanal", 12000000)]
    for block in "ABCDE":
        for number in range(1, 11):
            size, price = sizes[(number - 1) % 3]
            conn.execute(
                """
                INSERT INTO properties
                    (property_number, property_type, block, location, size, price, sale_status)
                VALUES (?, 'Residential', ?, ?, ?, ?, 'Available')
                """,
                (f"{block}-{number:02d}", block, f"Block {block}", size, price),
            )
    for number in range(1, 11):
        conn.execute(
            """
            INSERT INTO properties
                (property_number, property_type, block, location, size, price, sale_status)
            VALUES (?, 'Commercial', 'Commercial', 'Commercial Front', '20 x 40 ft', 8000000, 'Available')
            """,
            (f"S-{number:02d}",),
        )

    conn.execute(
        """
        INSERT INTO members
            (name, father_name, cnic, phone, email, username, password_hash, account_status)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'active')
        """,
        (
            "Ahmad Raza",
            "Muhammad Raza",
            "32203-1234567-1",
            "03001234567",
            "ahmad@example.com",
            "ahmad",
            generate_password_hash("member123"),
        ),
    )
    member_id = conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
    prop = conn.execute(
        "SELECT id, price FROM properties WHERE property_number = 'A-01'"
    ).fetchone()
    advance = 500000
    conn.execute(
        "UPDATE properties SET sale_status = 'Registered', owner_id = ? WHERE id = ?",
        (member_id, prop["id"]),
    )
    conn.execute(
        """
        INSERT INTO payment_plans (
            member_id, property_id, payment_type, advance_paid, installment_amount,
            remaining_amount, duration_years, agreement_status, is_current
        ) VALUES (?, ?, 'Installment', ?, 250000, ?, 3, 'Active', 1)
        """,
        (member_id, prop["id"], advance, prop["price"] - advance),
    )


def stats():
    conn = connect()
    row = conn.execute(
        """
        SELECT
            SUM(CASE WHEN property_type = 'Residential' THEN 1 ELSE 0 END) AS plots,
            SUM(CASE WHEN property_type = 'Commercial' THEN 1 ELSE 0 END) AS shops,
            SUM(CASE WHEN sale_status = 'Available' THEN 1 ELSE 0 END) AS available,
            SUM(CASE WHEN sale_status = 'Registered' THEN 1 ELSE 0 END) AS registered,
            SUM(CASE WHEN sale_status = 'For Sale' THEN 1 ELSE 0 END) AS for_sale,
            (SELECT COUNT(*) FROM members WHERE account_status = 'active') AS members
        FROM properties
        """
    ).fetchone()
    conn.close()
    return row


def public_properties(property_type=None, status=None, query=None):
    sql = """
        SELECT p.*,
            (
                SELECT payment_type FROM payment_plans pp
                WHERE pp.property_id = p.id AND pp.is_current = 1
            ) AS payment_type,
            (
                SELECT duration_years FROM payment_plans pp
                WHERE pp.property_id = p.id AND pp.is_current = 1
            ) AS duration_years
        FROM properties p
        WHERE 1 = 1
    """
    args = []
    if property_type in ("Residential", "Commercial"):
        sql += " AND p.property_type = ?"
        args.append(property_type)
    if status == "Installment":
        sql += """
            AND EXISTS (
                SELECT 1 FROM payment_plans pp
                WHERE pp.property_id = p.id AND pp.is_current = 1
                  AND pp.payment_type = 'Installment'
            )
        """
    elif status in ("Available", "Registered", "For Sale"):
        sql += " AND p.sale_status = ?"
        args.append(status)
    if query:
        sql += " AND UPPER(p.property_number) LIKE ?"
        args.append(f"%{query.upper()}%")
    sql += " ORDER BY p.property_type, p.property_number"
    conn = connect()
    rows = conn.execute(sql, args).fetchall()
    conn.close()
    return rows
