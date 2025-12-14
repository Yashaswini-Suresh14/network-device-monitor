from flask import Flask, render_template, request, redirect, url_for, session, jsonify, abort
import sqlite3, platform, subprocess, time, os
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(APP_DIR, "ping_results.db")

app = Flask(__name__)
app.secret_key = "replace_this_with_random_secret"  # change this before demo

# -------------------------
# Database helpers & init
# -------------------------
def get_db_conn():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_conn()
    cur = conn.cursor()
    # users table: role = 'admin' or 'viewer'
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT UNIQUE,
            password TEXT,
            role TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS devices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            ip TEXT,
            category TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id INTEGER,
            ip TEXT,
            status TEXT,
            checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    # create default admin if no users
    cur.execute("SELECT COUNT(*) as cnt FROM users")
    cnt = cur.fetchone()["cnt"]
    if cnt == 0:
        pw = generate_password_hash("admin123")
        cur.execute("INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
                    ("Administrator", "admin@example.com", pw, "admin"))
        conn.commit()
    conn.close()

init_db()

# -------------------------
# Auth helpers
# -------------------------
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login", next=request.path))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login", next=request.path))
        if session.get("role") != "admin":
            return "Forbidden", 403
        return f(*args, **kwargs)
    return decorated

# -------------------------
# Ping function (cross-platform)
# -------------------------
def ping_ip(ip):
    system = platform.system().lower()
    if system == "windows":
        cmd = ["ping", "-n", "1", "-w", "1000", ip]
    else:
        cmd = ["ping", "-c", "1", "-W", "1", ip]
    try:
        completed = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return "Online" if completed.returncode == 0 else "Offline"
    except Exception:
        return "Offline"

def save_check(device_id, ip, status):
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute("INSERT INTO results (device_id, ip, status) VALUES (?, ?, ?)", (device_id, ip, status))
    conn.commit()
    conn.close()

# -------------------------
# Auth routes
# -------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email","").strip().lower()
        password = request.form.get("password","")
        conn = get_db_conn()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE email=?", (email,))
        user = cur.fetchone()
        conn.close()
        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["email"] = user["email"]
            session["name"] = user["name"]
            session["role"] = user["role"]
            return redirect(url_for("dashboard"))
        else:
            return render_template("login.html", error="Invalid credentials")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# -------------------------
# Dashboard & pages
# -------------------------
@app.route("/")
@login_required
def dashboard():
    # load a few recent history rows for server render
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute("""SELECT r.id, r.device_id, r.ip, r.status, r.checked_at, d.name, d.category
                   FROM results r LEFT JOIN devices d ON r.device_id=d.id
                   ORDER BY r.id DESC LIMIT 10""")
    history = cur.fetchall()
    # load devices
    cur.execute("SELECT * FROM devices ORDER BY id DESC")
    devices = cur.fetchall()
    conn.close()
    return render_template("dashboard.html", devices=devices, history=history, user_role=session.get("role"), user_name=session.get("name"))

# Admin user management page (embedded in dashboard UI)
@app.route("/users", methods=["GET","POST"])
@admin_required
def manage_users():
    conn = get_db_conn()
    cur = conn.cursor()
    if request.method == "POST":
        name = request.form.get("name","").strip()
        email = request.form.get("email","").strip().lower()
        password = request.form.get("password","")
        role = request.form.get("role","viewer")
        if not email or not password:
            return redirect(url_for("manage_users"))
        pw_hash = generate_password_hash(password)
        try:
            cur.execute("INSERT INTO users (name,email,password,role) VALUES (?,?,?,?)", (name,email,pw_hash,role))
            conn.commit()
        except sqlite3.IntegrityError:
            pass
    cur.execute("SELECT id, name, email, role FROM users ORDER BY id DESC")
    rows = cur.fetchall()
    conn.close()
    return render_template("users.html", users=rows)

# -------------------------
# Device CRUD (admin)
# -------------------------
@app.route("/devices", methods=["POST"])
@admin_required
def add_device():
    data = request.form
    name = data.get("name","").strip()
    ip = data.get("ip","").strip()
    category = data.get("category","server")
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute("INSERT INTO devices (name, ip, category) VALUES (?, ?, ?)", (name, ip, category))
    conn.commit()
    conn.close()
    return redirect(url_for("dashboard"))

@app.route("/devices/<int:device_id>/delete", methods=["POST"])
@admin_required
def delete_device(device_id):
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM devices WHERE id=?", (device_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("dashboard"))

@app.route("/devices/<int:device_id>/edit", methods=["POST"])
@admin_required
def edit_device(device_id):
    name = request.form.get("name","").strip()
    ip = request.form.get("ip","").strip()
    category = request.form.get("category","server")
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute("UPDATE devices SET name=?, ip=?, category=? WHERE id=?", (name, ip, category, device_id))
    conn.commit()
    conn.close()
    return redirect(url_for("dashboard"))

# -------------------------
# API endpoints for JS interactions
# -------------------------
@app.route("/api/devices", methods=["GET","POST"])
@login_required
def api_devices():
    conn = get_db_conn()
    cur = conn.cursor()
    if request.method == "GET":
        cur.execute("SELECT * FROM devices ORDER BY id DESC")
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return jsonify(rows)
    else:
        if session.get("role") != "admin":
            return jsonify({"error":"forbidden"}), 403
        data = request.json or {}
        name = data.get("name","").strip()
        ip = data.get("ip","").strip()
        category = data.get("category","server")
        cur.execute("INSERT INTO devices (name, ip, category) VALUES (?, ?, ?)", (name, ip, category))
        conn.commit()
        did = cur.lastrowid
        conn.close()
        return jsonify({"id": did, "name": name, "ip": ip, "category": category}), 201

@app.route("/api/devices/<int:device_id>", methods=["PUT","DELETE"])
@login_required
def api_device_modify(device_id):
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM devices WHERE id=?", (device_id,))
    d = cur.fetchone()
    if not d:
        conn.close()
        return jsonify({"error":"not found"}), 404
    if request.method == "DELETE":
        if session.get("role") != "admin":
            conn.close(); return jsonify({"error":"forbidden"}), 403
        cur.execute("DELETE FROM devices WHERE id=?", (device_id,))
        conn.commit(); conn.close()
        return jsonify({"ok": True})
    else:
        if session.get("role") != "admin":
            conn.close(); return jsonify({"error":"forbidden"}), 403
        data = request.json or {}
        name = data.get("name", d["name"])
        ip = data.get("ip", d["ip"])
        category = data.get("category", d["category"])
        cur.execute("UPDATE devices SET name=?, ip=?, category=? WHERE id=?", (name, ip, category, device_id))
        conn.commit(); conn.close()
        return jsonify({"id": device_id, "name": name, "ip": ip, "category": category})

@app.route("/api/check", methods=["POST"])
@login_required
def api_check():
    data = request.json or {}
    ip = data.get("ip","").strip()
    device_id = data.get("device_id")
    if not ip:
        return jsonify({"error":"ip required"}), 400
    status = ping_ip(ip)
    save_check(device_id, ip, status)
    return jsonify({"ip": ip, "status": status})

@app.route("/api/history")
@login_required
def api_history():
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute("""SELECT r.id, r.device_id, r.ip, r.status, r.checked_at, d.name FROM results r LEFT JOIN devices d ON r.device_id=d.id ORDER BY r.id DESC LIMIT 50""")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify(rows)

@app.route("/api/stats")
@login_required
def api_stats():
    limit = int(request.args.get("limit", 20))
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute("SELECT status, COUNT(*) as cnt FROM (SELECT status FROM results ORDER BY id DESC LIMIT ?) GROUP BY status", (limit,))
    rows = {r["status"]: r["cnt"] for r in cur.fetchall()}
    conn.close()
    return jsonify({"Online": rows.get("Online", 0), "Offline": rows.get("Offline", 0)})

@app.route("/forgot")
def forgot():
    return "<h3 style='padding:20px;color:white;'>Please contact your admin to reset your password.</h3>"

# -------------------------
if __name__ == "__main__":
    app.run(debug=True)
