import re
from functools import wraps

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from db import connect, init_db, public_properties, stats

app = Flask(__name__, static_folder="public/static", static_url_path="/static")
app.secret_key = "smart-city-view-demo-key"

CNIC_RE = re.compile(r"^\d{5}-\d{7}-\d$")


@app.template_filter("pkr")
def pkr(value):
    return f"Rs {int(value):,}"


def login_required(role):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if session.get("role") != role:
                flash("Please sign in to continue.")
                return redirect(url_for("login", role=role))
            return view(*args, **kwargs)

        return wrapped

    return decorator


def clean(value, limit=80):
    return (value or "").strip()[:limit]


def money(value):
    try:
        amount = int(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        return None
    if amount < 0:
        return None
    return amount


def username_taken(conn, username, ignore_member_id=None):
    admin = conn.execute(
        "SELECT id FROM admins WHERE username = ?", (username,)
    ).fetchone()
    if admin:
        return True
    if ignore_member_id is None:
        member = conn.execute(
            "SELECT id FROM members WHERE username = ?", (username,)
        ).fetchone()
    else:
        member = conn.execute(
            "SELECT id FROM members WHERE username = ? AND id != ?",
            (username, ignore_member_id),
        ).fetchone()
    return member is not None


def read_buyer(form):
    buyer = {
        "name": clean(form.get("name"), 80),
        "father_name": clean(form.get("father_name"), 80),
        "cnic": clean(form.get("cnic"), 20),
        "phone": clean(form.get("phone"), 20),
        "email": clean(form.get("email"), 120),
        "username": clean(form.get("username"), 40).lower(),
        "password": form.get("password") or "",
    }
    if not all(
        [buyer["name"], buyer["father_name"], buyer["cnic"], buyer["phone"], buyer["username"]]
    ):
        return None, "Name, father name, CNIC, phone and username are required."
    if not CNIC_RE.match(buyer["cnic"]):
        return None, "CNIC must look like 32203-1234567-1."
    digits = re.sub(r"\D", "", buyer["phone"])
    if len(digits) < 10:
        return None, "Enter a valid phone number."
    if len(buyer["password"]) < 6:
        return None, "Password must be at least 6 characters."
    return buyer, None


def read_payment(form, price):
    payment_type = form.get("payment_type")
    if payment_type not in ("Full", "Installment"):
        return None, "Choose full payment or installments."
    if payment_type == "Full":
        return {
            "payment_type": "Full",
            "advance_paid": price,
            "installment_amount": 0,
            "remaining_amount": 0,
            "duration_years": 0,
            "agreement_status": "Active",
        }, None

    advance = money(form.get("advance_paid"))
    installment = money(form.get("installment_amount"))
    try:
        years = int(form.get("duration_years") or 0)
    except ValueError:
        years = 0
    agreement = clean(form.get("agreement_status"), 30) or "Active"
    if agreement not in ("Active", "Pending"):
        agreement = "Active"
    if advance is None or installment is None:
        return None, "Advance and installment amount must be numbers."
    if advance > price:
        return None, "Advance cannot be more than the property price."
    if installment <= 0 or years <= 0:
        return None, "Installment plans need an installment amount and a duration in years."
    return {
        "payment_type": "Installment",
        "advance_paid": advance,
        "installment_amount": installment,
        "remaining_amount": price - advance,
        "duration_years": years,
        "agreement_status": agreement,
    }, None


def create_member(conn, buyer):
    if username_taken(conn, buyer["username"]):
        return None, "That username is already in use."
    row = conn.execute(
        """
        INSERT INTO members
            (name, father_name, cnic, phone, email, username, password_hash, account_status)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'active')
        RETURNING id
        """,
        (
            buyer["name"],
            buyer["father_name"],
            buyer["cnic"],
            buyer["phone"],
            buyer["email"] or None,
            buyer["username"],
            generate_password_hash(buyer["password"]),
        ),
    ).fetchone()
    return row["id"], None


@app.route("/")
def home():
    featured = public_properties(property_type="Residential", status="Available")[:3]
    return render_template("index.html", stats=stats(), featured=featured)


@app.route("/about")
def about():
    return render_template("about.html", stats=stats())


@app.route("/properties")
def properties():
    property_type = request.args.get("type") or ""
    status = request.args.get("status") or ""
    query = clean(request.args.get("q"), 20)
    rows = public_properties(
        property_type=property_type or None,
        status=status or None,
        query=query or None,
    )
    return render_template(
        "properties.html",
        properties=rows,
        property_type=property_type,
        status=status,
        query=query,
    )


@app.route("/map")
def colony_map():
    return render_template("map.html")


@app.route("/contact")
def contact():
    return render_template("contact.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    role = request.args.get("role", "member")
    if role not in ("admin", "member"):
        role = "member"
    if request.method == "POST":
        role = request.form.get("role", "member")
        username = clean(request.form.get("username"), 40).lower()
        password = request.form.get("password") or ""
        conn = connect()
        if role == "admin":
            user = conn.execute(
                "SELECT * FROM admins WHERE username = ?", (username,)
            ).fetchone()
            if user and check_password_hash(user["password_hash"], password):
                session.clear()
                session["role"] = "admin"
                session["user_id"] = user["id"]
                session["name"] = user["name"]
                conn.close()
                return redirect(url_for("admin_home"))
        else:
            user = conn.execute(
                "SELECT * FROM members WHERE username = ?", (username,)
            ).fetchone()
            if user and check_password_hash(user["password_hash"], password):
                if user["account_status"] != "active":
                    conn.close()
                    flash("This member account was deactivated after a transfer.")
                    return render_template("login.html", role="member")
                session.clear()
                session["role"] = "member"
                session["user_id"] = user["id"]
                session["name"] = user["name"]
                conn.close()
                return redirect(url_for("member_home"))
        conn.close()
        flash("Username or password is incorrect.")
    return render_template("login.html", role=role)


@app.route("/logout")
def logout():
    session.clear()
    flash("You have signed out.")
    return redirect(url_for("home"))


@app.route("/admin")
@login_required("admin")
def admin_home():
    conn = connect()
    transfers = conn.execute(
        """
        SELECT t.transfer_date, t.notes, p.property_number,
               prev.name AS previous_name, nxt.name AS new_name
        FROM transfers t
        JOIN properties p ON p.id = t.property_id
        LEFT JOIN members prev ON prev.id = t.previous_owner_id
        JOIN members nxt ON nxt.id = t.new_owner_id
        ORDER BY t.id DESC
        LIMIT 6
        """
    ).fetchall()
    conn.close()
    return render_template("admin_dashboard.html", stats=stats(), transfers=transfers)


@app.route("/admin/allot", methods=["GET", "POST"])
@login_required("admin")
def admin_allot():
    conn = connect()
    available = conn.execute(
        """
        SELECT * FROM properties
        WHERE sale_status = 'Available'
        ORDER BY property_type, property_number
        """
    ).fetchall()
    if request.method == "POST":
        buyer, error = read_buyer(request.form)
        prop = None
        if not error:
            prop = conn.execute(
                "SELECT * FROM properties WHERE id = ? AND sale_status = 'Available'",
                (request.form.get("property_id"),),
            ).fetchone()
            if prop is None:
                error = "Select an available plot or shop from the fixed inventory."
        payment = None
        if not error:
            payment, error = read_payment(request.form, prop["price"])
        member_id = None
        if not error:
            member_id, error = create_member(conn, buyer)
        if error:
            conn.close()
            flash(error)
            return render_template("admin_allot.html", properties=available, form=request.form)
        conn.execute(
            """
            UPDATE properties
            SET sale_status = 'Registered', owner_id = ?
            WHERE id = ?
            """,
            (member_id, prop["id"]),
        )
        conn.execute(
            """
            INSERT INTO payment_plans (
                member_id, property_id, payment_type, advance_paid, installment_amount,
                remaining_amount, duration_years, agreement_status, is_current
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)
            """,
            (
                member_id,
                prop["id"],
                payment["payment_type"],
                payment["advance_paid"],
                payment["installment_amount"],
                payment["remaining_amount"],
                payment["duration_years"],
                payment["agreement_status"],
            ),
        )
        conn.commit()
        conn.close()
        flash(
            f"{prop['property_number']} allotted to {buyer['name']}. "
            f"Member login: {buyer['username']}"
        )
        return redirect(url_for("admin_inventory"))
    conn.close()
    return render_template("admin_allot.html", properties=available, form={})


@app.route("/admin/inventory")
@login_required("admin")
def admin_inventory():
    query = clean(request.args.get("q"), 20)
    sql = """
        SELECT p.*, m.name AS owner_name, m.account_status,
               pp.payment_type, pp.advance_paid, pp.installment_amount,
               pp.remaining_amount, pp.duration_years, pp.agreement_status
        FROM properties p
        LEFT JOIN members m ON m.id = p.owner_id
        LEFT JOIN payment_plans pp ON pp.property_id = p.id AND pp.is_current = 1
        WHERE 1 = 1
    """
    args = []
    if query:
        sql += " AND UPPER(p.property_number) LIKE ?"
        args.append(f"%{query.upper()}%")
    sql += " ORDER BY p.property_type, p.property_number"
    conn = connect()
    rows = conn.execute(sql, args).fetchall()
    conn.close()
    return render_template("admin_inventory.html", properties=rows, query=query)


@app.route("/admin/transfer", methods=["GET", "POST"])
@login_required("admin")
def admin_transfer():
    conn = connect()
    owned = conn.execute(
        """
        SELECT p.*, m.name AS owner_name
        FROM properties p
        JOIN members m ON m.id = p.owner_id
        WHERE p.sale_status IN ('Registered', 'For Sale')
        ORDER BY p.property_number
        """
    ).fetchall()
    if request.method == "POST":
        buyer, error = read_buyer(request.form)
        prop = None
        if not error:
            prop = conn.execute(
                """
                SELECT * FROM properties
                WHERE id = ? AND sale_status IN ('Registered', 'For Sale') AND owner_id IS NOT NULL
                """,
                (request.form.get("property_id"),),
            ).fetchone()
            if prop is None:
                error = "Select a registered plot or shop to transfer."
        payment = None
        if not error:
            payment, error = read_payment(request.form, prop["price"])
        member_id = None
        if not error:
            member_id, error = create_member(conn, buyer)
        if error:
            conn.rollback()
            conn.close()
            flash(error)
            return render_template("admin_transfer.html", properties=owned, form=request.form)

        previous_id = prop["owner_id"]
        conn.execute(
            "UPDATE payment_plans SET is_current = 0 WHERE property_id = ? AND is_current = 1",
            (prop["id"],),
        )
        conn.execute(
            "UPDATE members SET account_status = 'inactive' WHERE id = ?",
            (previous_id,),
        )
        conn.execute(
            """
            UPDATE properties
            SET owner_id = ?, sale_status = 'Registered'
            WHERE id = ?
            """,
            (member_id, prop["id"]),
        )
        conn.execute(
            """
            INSERT INTO payment_plans (
                member_id, property_id, payment_type, advance_paid, installment_amount,
                remaining_amount, duration_years, agreement_status, is_current
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)
            """,
            (
                member_id,
                prop["id"],
                payment["payment_type"],
                payment["advance_paid"],
                payment["installment_amount"],
                payment["remaining_amount"],
                payment["duration_years"],
                payment["agreement_status"],
            ),
        )
        conn.execute(
            """
            INSERT INTO transfers
                (property_id, previous_owner_id, new_owner_id, transfer_date, notes, transfer_status)
            VALUES (?, ?, ?, CURRENT_DATE, ?, 'Completed')
            """,
            (prop["id"], previous_id, member_id, clean(request.form.get("notes"), 240)),
        )
        conn.commit()
        conn.close()
        flash(
            f"{prop['property_number']} transferred to {buyer['name']}. "
            "The previous member can no longer sign in."
        )
        return redirect(url_for("admin_inventory"))
    conn.close()
    return render_template("admin_transfer.html", properties=owned, form={})


def read_property(form, conn, exclude_id=None):
    number = clean(form.get("property_number"), 20).upper()
    property_type = form.get("property_type")
    block = clean(form.get("block"), 40)
    location = clean(form.get("location"), 80)
    size = clean(form.get("size"), 40)
    price = money(form.get("price"))
    if not re.fullmatch(r"[A-Z0-9]+(-[A-Z0-9]+)*", number or ""):
        return None, "Use a property number such as A-11 or S-11."
    if property_type not in ("Residential", "Commercial"):
        return None, "Choose Residential or Commercial."
    if not block or not location or not size:
        return None, "Block, location and size are required."
    if price is None or price <= 0:
        return None, "Price must be a number greater than zero."
    sql = "SELECT id FROM properties WHERE property_number = ?"
    args = [number]
    if exclude_id is not None:
        sql += " AND id != ?"
        args.append(exclude_id)
    if conn.execute(sql, args).fetchone():
        return None, "That property number is already in the inventory."
    return {
        "property_number": number,
        "property_type": property_type,
        "block": block,
        "location": location,
        "size": size,
        "price": price,
    }, None


@app.route("/admin/property/add", methods=["GET", "POST"])
@login_required("admin")
def admin_add_property():
    if request.method == "POST":
        conn = connect()
        record, error = read_property(request.form, conn)
        if error:
            conn.close()
            flash(error)
            return render_template("admin_property_form.html", form=request.form, mode="add")
        conn.execute(
            """
            INSERT INTO properties
                (property_number, property_type, block, location, size, price, sale_status)
            VALUES (?, ?, ?, ?, ?, ?, 'Available')
            """,
            (
                record["property_number"],
                record["property_type"],
                record["block"],
                record["location"],
                record["size"],
                record["price"],
            ),
        )
        conn.commit()
        conn.close()
        flash(f"{record['property_number']} added. It is Available.")
        return redirect(url_for("admin_inventory"))
    return render_template("admin_property_form.html", form={}, mode="add")


@app.route("/admin/property/<int:property_id>/edit", methods=["GET", "POST"])
@login_required("admin")
def admin_edit_property(property_id):
    conn = connect()
    prop = conn.execute(
        "SELECT * FROM properties WHERE id = ?", (property_id,)
    ).fetchone()
    if prop is None:
        conn.close()
        flash("That property is not in the inventory.")
        return redirect(url_for("admin_inventory"))
    if request.method == "POST":
        record, error = read_property(request.form, conn, exclude_id=property_id)
        if error:
            conn.close()
            flash(error)
            return render_template(
                "admin_property_form.html", form=request.form, mode="edit", property=prop
            )
        conn.execute(
            """
            UPDATE properties
            SET property_number = ?, property_type = ?, block = ?, location = ?, size = ?, price = ?
            WHERE id = ?
            """,
            (
                record["property_number"],
                record["property_type"],
                record["block"],
                record["location"],
                record["size"],
                record["price"],
                property_id,
            ),
        )
        conn.commit()
        conn.close()
        flash(f"{record['property_number']} updated.")
        return redirect(url_for("admin_inventory"))
    conn.close()
    return render_template(
        "admin_property_form.html", form=dict(prop), mode="edit", property=prop
    )


@app.route("/admin/property/<int:property_id>/delete", methods=["POST"])
@login_required("admin")
def admin_delete_property(property_id):
    conn = connect()
    prop = conn.execute(
        "SELECT * FROM properties WHERE id = ?", (property_id,)
    ).fetchone()
    if prop is None:
        conn.close()
        flash("That property is not in the inventory.")
        return redirect(url_for("admin_inventory"))
    conn.execute("DELETE FROM payment_plans WHERE property_id = ?", (property_id,))
    conn.execute("DELETE FROM transfers WHERE property_id = ?", (property_id,))
    conn.execute("DELETE FROM properties WHERE id = ?", (property_id,))
    conn.commit()
    conn.close()
    flash(f"{prop['property_number']} deleted.")
    return redirect(url_for("admin_inventory"))


@app.route("/admin/status", methods=["GET", "POST"])
@login_required("admin")
def admin_status():
    conn = connect()
    rows = conn.execute(
        "SELECT * FROM properties ORDER BY property_type, property_number"
    ).fetchall()
    if request.method == "POST":
        prop = conn.execute(
            "SELECT * FROM properties WHERE id = ?",
            (request.form.get("property_id"),),
        ).fetchone()
        new_status = request.form.get("sale_status")
        error = None
        if prop is None:
            error = "That property is not in the fixed inventory."
        elif new_status not in ("Available", "Registered", "For Sale"):
            error = "Choose Available, Registered or For Sale."
        elif new_status == "Available" and prop["owner_id"] is not None:
            error = "A property with an owner cannot be marked Available. Transfer it first."
        elif new_status in ("Registered", "For Sale") and prop["owner_id"] is None:
            error = "Allot the property before marking it Registered or For Sale."
        if error:
            conn.close()
            flash(error)
            return render_template("admin_status.html", properties=rows)
        conn.execute(
            "UPDATE properties SET sale_status = ? WHERE id = ?",
            (new_status, prop["id"]),
        )
        conn.commit()
        conn.close()
        flash(f"{prop['property_number']} is now {new_status}.")
        return redirect(url_for("admin_inventory"))
    conn.close()
    return render_template("admin_status.html", properties=rows)


@app.route("/member")
@login_required("member")
def member_home():
    conn = connect()
    member = conn.execute(
        "SELECT * FROM members WHERE id = ? AND account_status = 'active'",
        (session["user_id"],),
    ).fetchone()
    if member is None:
        conn.close()
        session.clear()
        flash("This member account is not active.")
        return redirect(url_for("login", role="member"))
    record = conn.execute(
        """
        SELECT p.*, pp.payment_type, pp.advance_paid, pp.installment_amount,
               pp.remaining_amount, pp.duration_years, pp.agreement_status
        FROM properties p
        LEFT JOIN payment_plans pp ON pp.property_id = p.id AND pp.is_current = 1
            AND pp.member_id = p.owner_id
        WHERE p.owner_id = ?
        """,
        (member["id"],),
    ).fetchone()
    conn.close()
    return render_template("member_dashboard.html", member=member, record=record)


init_db()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
