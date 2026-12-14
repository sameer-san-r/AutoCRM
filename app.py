from flask import Flask, jsonify, request, render_template
from flask import session, redirect, url_for
import os
import hmac
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector

app = Flask(__name__)

app.secret_key = os.environ.get("FLASK_SECRET_KEY")
if not app.secret_key:
    raise RuntimeError("FLASK_SECRET_KEY must be set before starting AutoCRM.")

# ---------------- mysql config ----------------
db_config = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "user": os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASSWORD", ""),
    "database": os.environ.get("DB_NAME", "car_dealership_crm"),
}

def get_conn():
    return mysql.connector.connect(**db_config)

def log_page_view(path):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "insert into page_views (path, ip, user_agent) values (%s, %s, %s)",
        (path, request.remote_addr, request.headers.get("User-Agent", "")[:255])
    )
    conn.commit()
    cur.close()
    conn.close()

def get_user_by_username(username):
    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    cur.execute("select * from users where username=%s", (username,))
    user = cur.fetchone()
    cur.close()
    conn.close()
    return user

def require_role(role):
    def decorator(fn):
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login_choice"))
            if session.get("role") != role:
                return "unauthorized", 403
            return fn(*args, **kwargs)
        wrapper.__name__ = fn.__name__
        return wrapper
    return decorator

# ---------------- pages ----------------

def administrator_exists(cursor):
    cursor.execute("select 1 from users where role='admin' limit 1")
    return cursor.fetchone() is not None


@app.get("/setup-admin")
def setup_admin_page():
    conn = get_conn()
    cur = conn.cursor()
    try:
        if administrator_exists(cur):
            return "Administrator setup is closed.", 404
        if not os.environ.get("ADMIN_SETUP_TOKEN"):
            return "Administrator setup is not configured.", 503
        return render_template("setup_admin.html")
    finally:
        cur.close()
        conn.close()


@app.post("/setup-admin")
def setup_admin():
    configured_token = os.environ.get("ADMIN_SETUP_TOKEN", "")
    submitted_token = request.form.get("setup_token", "")
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    if not configured_token or not hmac.compare_digest(submitted_token, configured_token):
        return "Invalid setup credentials.", 403
    if not username or len(username) > 50 or not password:
        return render_template("setup_admin.html", error="Enter a username and password."), 400

    conn = get_conn()
    cur = conn.cursor()
    lock_acquired = False
    try:
        cur.execute("select get_lock('autocrm_admin_setup', 10)")
        lock_acquired = cur.fetchone()[0] == 1
        if not lock_acquired:
            return "Administrator setup is busy. Try again.", 503

        if administrator_exists(cur):
            return "Administrator setup is closed.", 409

        cur.execute(
            "insert into users (username, password_hash, role) values (%s, %s, 'admin')",
            (username, generate_password_hash(password)),
        )
        conn.commit()
        return "Administrator account created. Sign in at /login/admin.", 201
    except mysql.connector.IntegrityError:
        conn.rollback()
        return render_template("setup_admin.html", error="That username is already in use."), 409
    finally:
        if lock_acquired:
            cur.execute("select release_lock('autocrm_admin_setup')")
        cur.close()
        conn.close()

@app.get("/register")
def register_page():
    return render_template("register.html")


@app.post("/register")
def register_post():
    name = request.form.get("name", "").strip()
    phone = request.form.get("phone", "").strip()
    email = request.form.get("email", "").strip() or None
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    # basic validation
    if not name or not phone or not username or not password:
        return render_template("register.html", error="please fill all required fields")

    conn = get_conn()
    cur = conn.cursor(dictionary=True)

    try:
        # 1) check username already exists
        cur.execute("select user_id from users where username=%s", (username,))
        if cur.fetchone():
            return render_template("register.html", error="username already exists")

        # 2) create customer row
        cur2 = conn.cursor()
        cur2.execute("""
            insert into customer (name, phone, email, car_model_interest, budget)
            values (%s, %s, %s, %s, %s)
        """, (name, phone, email, None, None))
        conn.commit()
        customer_id = cur2.lastrowid
        cur2.close()

        # 3) create user row with hashed password
        pw_hash = generate_password_hash(password)
        cur3 = conn.cursor()
        cur3.execute("""
            insert into users (username, password_hash, role, customer_id)
            values (%s, %s, 'customer', %s)
        """, (username, pw_hash, customer_id))
        conn.commit()
        user_id = cur3.lastrowid
        cur3.close()

    except mysql.connector.IntegrityError as e:
        # could be duplicate phone (because phone unique in customer)
        return render_template("register.html", error=f"registration failed: {e}")
    finally:
        cur.close()
        conn.close()

    # auto-login
    session["user_id"] = user_id
    session["role"] = "customer"
    session["customer_id"] = customer_id

    return redirect(url_for("customer_dashboard"))

@app.get("/dashboard/admin")
@require_role("admin")
def admin_dashboard():
    conn = get_conn()
    cur = conn.cursor(dictionary=True)

    cur.execute("select count(*) as total_customers from customer")
    total_customers = cur.fetchone()["total_customers"]

    cur.execute("select count(*) as total_testdrives from test_drive_booking")
    total_testdrives = cur.fetchone()["total_testdrives"]

    cur.execute("select avg(rating) as avg_rating from feedback")
    avg_rating = cur.fetchone()["avg_rating"]

    # NEW: website view stats
    cur.execute("select count(*) as total_views from page_views")
    total_views = cur.fetchone()["total_views"]

    cur.execute("select count(distinct ip) as unique_visitors from page_views")
    unique_visitors = cur.fetchone()["unique_visitors"]

    cur.execute("""
        select lead_status, count(*) as cnt
        from customer
        group by lead_status
        order by cnt desc
    """)
    lead_status = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        "admin_dashboard.html",
        total_customers=total_customers,
        total_testdrives=total_testdrives,
        avg_rating=avg_rating,
        total_views=total_views,
        unique_visitors=unique_visitors,
        lead_status=lead_status
    )

@app.get("/dashboard/customer")
@require_role("customer")
def customer_dashboard():
    customer_id = session.get("customer_id")
    if not customer_id:
        return "no customer linked to this account", 400

    conn = get_conn()
    cur = conn.cursor(dictionary=True)

    cur.execute("select * from customer where customer_id=%s", (customer_id,))
    customer = cur.fetchone()

    cur.execute("""
        select testdrive_id, scheduled_at, status, created_at
        from test_drive_booking
        where customer_id=%s
        order by testdrive_id desc
    """, (customer_id,))
    testdrives = cur.fetchall()

    cur.execute("""
        select feedback_id, rating, comments, created_at
        from feedback
        where customer_id=%s
        order by feedback_id desc
    """, (customer_id,))
    feedbacks = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        "customer_dashboard.html",
        customer=customer,
        testdrives=testdrives,
        feedbacks=feedbacks
    )

@app.get("/login")
def login_choice():
    log_page_view("/")
    return render_template("login.html")   # optional chooser

@app.get("/login/admin")
def login_admin_page():
    return render_template("admin.html")   # your file

@app.get("/login/customer")
def login_customer_page():
    return render_template("customer.html")  # your file

@app.post("/login/admin")
def login_admin_post():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    user = get_user_by_username(username)
    if not user or user["role"] != "admin" or not check_password_hash(user["password_hash"], password):
        return render_template("admin.html", error="invalid admin credentials")

    session["user_id"] = user["user_id"]
    session["role"] = user["role"]
    session["customer_id"] = user.get("customer_id")
    return redirect(url_for("admin_dashboard"))

@app.post("/login/customer")
def login_customer_post():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    user = get_user_by_username(username)
    if not user or user["role"] != "customer" or not check_password_hash(user["password_hash"], password):
        return render_template("customer.html", error="invalid customer credentials")

    session["user_id"] = user["user_id"]
    session["role"] = user["role"]
    session["customer_id"] = user.get("customer_id")
    return redirect(url_for("customer_dashboard"))

@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.get("/")
def home():
    log_page_view("/")
    return render_template("index.html")

@app.get("/enquiry")
def enquiry_page():
    log_page_view("/")
    return render_template("enquiry.html")

@app.get("/customers")
def customers_page():
    log_page_view("/")
    return render_template("customers.html")

@app.get("/testdrive")
def testdrive_page():
    log_page_view("/")
    return render_template("testdrive.html")

@app.get("/feedback")
def feedback_page():
    log_page_view("/")
    return render_template("feedback.html")

@app.get("/chatbot")
def chatbot_page():
    log_page_view("/")
    return render_template("chatbot.html")

# ---------------- api: health/db test ----------------
@app.get("/api/db-test")
def db_test():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("select 'mysql connected' as msg;")
    msg = cur.fetchone()[0]
    cur.close()
    conn.close()
    return jsonify({"message": msg})

# ---------------- api: customers ----------------
@app.get("/api/customers")
def api_list_customers():
    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        select customer_id, name, phone, email, car_model_interest, budget,
               lead_status, created_at
        from customer
        order by customer_id desc
        limit 200
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify(rows)

@app.post("/api/enquiry")
def api_add_enquiry():
    data = request.get_json(force=True)

    name = (data.get("name") or "").strip()
    phone = (data.get("phone") or "").strip()
    email = (data.get("email") or "").strip() or None
    car_model_interest = (data.get("car_model_interest") or "").strip() or None
    budget = data.get("budget") or None

    if not name or not phone or not car_model_interest:
        return jsonify({"error": "name, phone, and car_model_interest are required"}), 400

    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("""
            insert into customer (name, phone, email, car_model_interest, budget)
            values (%s, %s, %s, %s, %s)
        """, (name, phone, email, car_model_interest, budget))
        conn.commit()
        new_id = cur.lastrowid
    except mysql.connector.IntegrityError as e:
        # likely duplicate phone because phone is unique
        return jsonify({"error": "duplicate phone", "details": str(e)}), 409
    finally:
        cur.close()
        conn.close()

    return jsonify({"message": "enquiry saved", "customer_id": new_id}), 201

@app.patch("/api/customers/<int:customer_id>/status")
def api_update_lead_status(customer_id):
    data = request.get_json(force=True)
    lead_status = (data.get("lead_status") or "").strip().lower()

    allowed = {"new", "contacted", "interested", "test_drive_scheduled", "purchased", "lost"}
    if lead_status not in allowed:
        return jsonify({"error": f"lead_status must be one of {sorted(allowed)}"}), 400

    conn = get_conn()
    cur = conn.cursor()
    cur.execute("update customer set lead_status=%s where customer_id=%s", (lead_status, customer_id))
    conn.commit()
    updated = cur.rowcount
    cur.close()
    conn.close()

    if updated == 0:
        return jsonify({"error": "customer not found"}), 404

    return jsonify({"message": "status updated", "customer_id": customer_id, "lead_status": lead_status})

# ---------------- api: test drive ----------------
@app.post("/api/testdrive")
def api_book_testdrive():
    data = request.get_json(force=True)

    customer_id = data.get("customer_id")
    scheduled_at = data.get("scheduled_at")  # expect "YYYY-MM-DD HH:MM:SS"
    status = (data.get("status") or "scheduled").strip().lower()

    if not customer_id or not scheduled_at:
        return jsonify({"error": "customer_id and scheduled_at are required"}), 400

    allowed = {"scheduled", "completed", "cancelled"}
    if status not in allowed:
        return jsonify({"error": f"status must be one of {sorted(allowed)}"}), 400

    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("""
            insert into test_drive_booking (customer_id, scheduled_at, status)
            values (%s, %s, %s)
        """, (customer_id, scheduled_at, status))
        conn.commit()
        new_id = cur.lastrowid
    except mysql.connector.Error as e:
        return jsonify({"error": str(e)}), 400
    finally:
        cur.close()
        conn.close()

    return jsonify({"message": "test drive booked", "testdrive_id": new_id}), 201

# ---------------- api: feedback ----------------
@app.post("/api/feedback")
def api_add_feedback():
    data = request.get_json(force=True)

    customer_id = data.get("customer_id")
    rating = data.get("rating")
    comments = (data.get("comments") or "").strip() or None

    if not customer_id or not rating:
        return jsonify({"error": "customer_id and rating are required"}), 400

    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("""
            insert into feedback (customer_id, rating, comments)
            values (%s, %s, %s)
        """, (customer_id, rating, comments))
        conn.commit()
        new_id = cur.lastrowid
    except mysql.connector.Error as e:
        return jsonify({"error": str(e)}), 400
    finally:
        cur.close()
        conn.close()

    return jsonify({"message": "feedback saved", "feedback_id": new_id}), 201

# ---------------- optional: chatbot api from db ----------------
@app.post("/api/chat")
def api_chat():
    data = request.get_json(force=True)
    message = (data.get("message") or "").strip().lower()
    if not message:
        return jsonify({"reply": "please type a message."})

    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    cur.execute("select keyword, answer from chatbot")
    faqs = cur.fetchall()
    cur.close()
    conn.close()

    for row in faqs:
        key = (row["keyword"] or "").strip().lower()
        if key and key in message:
            return jsonify({"reply": row["answer"]})

    return jsonify({"reply": "sorry, i didn't understand. try: models, test drive, offers, timing, contact, price."})

# ---------------- run ----------------
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
